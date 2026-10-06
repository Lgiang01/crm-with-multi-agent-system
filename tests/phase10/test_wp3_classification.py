"""Tests for Phase 10 WP3: Deal Stage Classification Service.

Covers:
- Server-side authoritative DB classification (INVAR-P10-02, INVAR-P10-03)
- Stage classification types: ORDINARY, SUCCESS_STAGE, CONDITIONAL_SUCCESS_STAGE
- Zero trust on client-side stage labels
- Stage lookup by ID and instance
- Entity not found and invalid types
- Transition validation: department isolation (DEAL-04), self-transitions, closed deals
"""

import uuid
from django.test import TestCase
from django.contrib.auth import get_user_model

from decimal import Decimal
from django.utils import timezone
from common.models import Department
from crm.models import Deal, Stage, ClosingReason, Currency
from agent_runtime.services.deal_stage_classification import (
    classify_deal_stage,
    requires_dual_approval,
    validate_stage_transition,
    StageClassification,
)
from crm.services.dto import (
    EntityNotFoundError,
    InvariantViolationError,
    PermissionDeniedError,
)

from django.contrib.auth.models import Group
User = get_user_model()


class TestDealStageClassification(TestCase):
    """Test suite for server-side authoritative deal stage classification."""

    def setUp(self):
        self.coworkers_group, _ = Group.objects.get_or_create(name="co-workers")
        self.dept_sales = Department.objects.create(
            name=f"Enterprise Sales {uuid.uuid4().hex[:6]}",
        )
        self.dept_marketing = Department.objects.create(
            name=f"Marketing Dept {uuid.uuid4().hex[:6]}",
        )

        self.rep_user = User.objects.create_user(
            username=f"sales_rep_{uuid.uuid4().hex[:6]}",
            email="rep@example.com",
            password="password123",
            is_staff=True,
        )
        self.rep_user.groups.add(self.coworkers_group, self.dept_sales)

        # 3 Stages for sales department:
        # 1. Ordinary
        self.stage_discovery = Stage.objects.create(
            name="Discovery & Qualified",
            department=self.dept_sales,
            index_number=10,
            success_stage=False,
            conditional_success_stage=False,
        )
        # 2. Success (Terminal Won)
        self.stage_won = Stage.objects.create(
            name="Closed Won Direct",
            department=self.dept_sales,
            index_number=90,
            success_stage=True,
            conditional_success_stage=False,
        )
        # 3. Conditional Success
        self.stage_conditional = Stage.objects.create(
            name="Closed Won Escrow",
            department=self.dept_sales,
            index_number=80,
            success_stage=False,
            conditional_success_stage=True,
        )

        # Stage belonging to another department
        self.stage_marketing = Stage.objects.create(
            name="Campaign Lead",
            department=self.dept_marketing,
            index_number=10,
            success_stage=False,
            conditional_success_stage=False,
        )

        self.close_reason = ClosingReason.objects.create(
            name="Customer Signed Contract",
            department=self.dept_sales,
            success_reason=True,
            index_number=1,
        )

        self.currency = Currency.objects.create(
            name=f"USD_{uuid.uuid4().hex[:4]}",
            rate_to_state_currency=Decimal("1.0"),
            rate_to_marketing_currency=Decimal("1.0"),
            is_state_currency=True,
            is_marketing_currency=True,
        )

        self.deal = Deal.objects.create(
            name="ACME Core Expansion",
            ticket="TKT-ACME-01",
            owner=self.rep_user,
            department=self.dept_sales,
            stage=self.stage_discovery,
            currency=self.currency,
            amount=Decimal("100000.00"),
            next_step="Initial Review",
            next_step_date=timezone.now().date(),
        )

    def test_ordinary_stage_classification(self):
        """Standard stages evaluate to StageClassification.ORDINARY."""
        classification = classify_deal_stage(self.stage_discovery)
        self.assertEqual(classification, StageClassification.ORDINARY)
        self.assertFalse(requires_dual_approval(classification))

    def test_success_stage_classification(self):
        """Terminal Won stages evaluate to StageClassification.SUCCESS_STAGE."""
        classification = classify_deal_stage(self.stage_won)
        self.assertEqual(classification, StageClassification.SUCCESS_STAGE)
        self.assertTrue(requires_dual_approval(classification))

    def test_conditional_success_stage_classification(self):
        """Conditional Won stages evaluate to StageClassification.CONDITIONAL_SUCCESS_STAGE."""
        classification = classify_deal_stage(self.stage_conditional)
        self.assertEqual(classification, StageClassification.CONDITIONAL_SUCCESS_STAGE)
        self.assertTrue(requires_dual_approval(classification))

    def test_stage_lookup_by_integer_id(self):
        """Classification accepts integer stage ID and queries authoritative DB."""
        classification = classify_deal_stage(self.stage_won.id)
        self.assertEqual(classification, StageClassification.SUCCESS_STAGE)
        self.assertTrue(requires_dual_approval(classification))

    def test_stage_not_found_raises_entity_not_found(self):
        """Non-existent stage ID raises EntityNotFoundError."""
        with self.assertRaises(EntityNotFoundError) as ctx:
            classify_deal_stage(999999)
        self.assertIn("not exist", str(ctx.exception).lower())

    def test_invalid_stage_type_raises_value_error(self):
        """Non-integer, non-Stage input raises ValueError."""
        with self.assertRaises(ValueError) as ctx:
            classify_deal_stage("invalid_stage_identifier")
        self.assertIn("expected stage instance or integer id", str(ctx.exception).lower())

    def test_reject_client_side_classification_invar_p10_02(self):
        """INVAR-P10-02: Client-side assertion cannot bypass DB check for dual approval."""
        # Even if a malicious client modifies in-memory attributes on an untrusted object,
        # querying by ID pulls the authoritative record from DB.
        untrusted_stage_id = self.stage_won.id
        # Authoritative classification must identify it as SUCCESS_STAGE
        self.assertEqual(classify_deal_stage(untrusted_stage_id), StageClassification.SUCCESS_STAGE)
        self.assertTrue(requires_dual_approval(untrusted_stage_id))

    def test_requires_dual_approval_enum_and_str(self):
        """requires_dual_approval works with enum values, str names, and stage IDs."""
        self.assertTrue(requires_dual_approval(StageClassification.SUCCESS_STAGE))
        self.assertTrue(requires_dual_approval(StageClassification.CONDITIONAL_SUCCESS_STAGE))
        self.assertFalse(requires_dual_approval(StageClassification.ORDINARY))

        # String representation
        self.assertTrue(requires_dual_approval("SUCCESS_STAGE"))
        self.assertTrue(requires_dual_approval("CONDITIONAL_SUCCESS_STAGE"))
        self.assertTrue(requires_dual_approval("SUCCESS"))
        self.assertTrue(requires_dual_approval("CONDITIONAL_SUCCESS"))
        self.assertFalse(requires_dual_approval("ORDINARY"))

        # Raw DB objects and IDs
        self.assertTrue(requires_dual_approval(self.stage_won))
        self.assertTrue(requires_dual_approval(self.stage_won.id))
        self.assertFalse(requires_dual_approval(self.stage_discovery))
        self.assertFalse(requires_dual_approval(self.stage_discovery.id))

    def test_validate_stage_transition_success(self):
        """Valid transition within same department succeeds and returns target Stage and classification."""
        target_stage, classification = validate_stage_transition(self.deal, self.stage_won.id)
        self.assertEqual(target_stage.id, self.stage_won.id)
        self.assertEqual(classification, StageClassification.SUCCESS_STAGE)

    def test_validate_stage_transition_department_mismatch_deal_04(self):
        """DEAL-04: Transition to a stage from a different department is strictly blocked."""
        with self.assertRaises(InvariantViolationError) as ctx:
            validate_stage_transition(self.deal, self.stage_marketing.id)
        self.assertIn("department mismatch", str(ctx.exception).lower())

    def test_validate_stage_transition_identical_current_stage(self):
        """Transitioning to the identical current stage is rejected."""
        with self.assertRaises(InvariantViolationError) as ctx:
            validate_stage_transition(self.deal, self.stage_discovery.id)
        self.assertIn("already in stage", str(ctx.exception).lower())

    def test_validate_stage_transition_deal_closed(self):
        """Transitioning an already closed deal is strictly rejected."""
        self.deal.closed = True
        self.deal.closing_reason = self.close_reason
        self.deal.save()

        with self.assertRaises(InvariantViolationError) as ctx:
            validate_stage_transition(self.deal, self.stage_won.id)
        self.assertIn("cannot change stage on a closed deal", str(ctx.exception).lower())
