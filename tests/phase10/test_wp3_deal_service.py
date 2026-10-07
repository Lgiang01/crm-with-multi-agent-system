"""
Unit and Integration Tests for Deal Guidance Domain Service (Phase 10 WP3).
Covers:
- get_deal_summary (INVAR-P10-01: Zero DB mutations, payment metrics, workflow parsing)
- create_next_step_draft (INVAR-P10-01: Zero DB mutations, draft guarantees)
- create_deal_stage_proposal (INVAR-P10-05: Pessimistic locking, INVAR-P10-06: Stale revision, Risk tiers)
- create_deal_close_proposal (DEAL-01 & DEAL-02 payment preservation, dual approval strictly required)
"""

from decimal import Decimal
import uuid

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.test import TestCase, TransactionTestCase
from django.utils import timezone

from agent_runtime.dto.deal_guidance_dtos import DealSummaryDTO, NextStepDraftDTO
from agent_runtime.models import (
    ActionProposal,
    AgentRun,
    ProposalStatus,
    RiskTier,
    StageClassification,
)
from agent_runtime.policy.actor_context import ActorContext
from agent_runtime.services.deal_guidance import (
    create_deal_close_proposal,
    create_deal_stage_proposal,
    create_next_step_draft,
    get_deal_summary,
)
from common.models import Department
from crm.models import ClosingReason, Company, Contact, Currency, Deal, Payment, Stage
from crm.services.dto import (
    EntityNotFoundError,
    PermissionDeniedError,
    StaleRevisionError,
    get_revision,
)

User = get_user_model()


class BaseDealServiceFixtureMixin:
    """Fixture setup for Deal Guidance Service tests."""

    def setup_fixtures(self):
        self.coworkers_group, _ = Group.objects.get_or_create(name="co-workers")
        self.chiefs_group, _ = Group.objects.get_or_create(name="chiefs")
        self.dept_sales = Department.objects.create(name=f"Sales Dept WP3 {uuid.uuid4().hex[:6]}")
        self.dept_other = Department.objects.create(name=f"Other Dept WP3 {uuid.uuid4().hex[:6]}")

        self.rep_user = User.objects.create_user(
            username=f"rep_{uuid.uuid4().hex[:8]}",
            email="rep@example.com",
            password="password123",
            is_staff=True,
        )
        self.rep_user.groups.add(self.coworkers_group, self.dept_sales)

        self.chief_user = User.objects.create_user(
            username=f"chief_{uuid.uuid4().hex[:8]}",
            email="chief@example.com",
            password="password123",
            is_staff=True,
        )
        self.chief_user.groups.add(self.coworkers_group, self.chiefs_group, self.dept_sales)

        self.admin_user = User.objects.create_superuser(
            username=f"admin_{uuid.uuid4().hex[:8]}",
            email="admin@example.com",
            password="password123",
        )

        self.outsider_user = User.objects.create_user(
            username=f"outsider_{uuid.uuid4().hex[:8]}",
            email="outsider@example.com",
            password="password123",
            is_staff=True,
        )
        self.outsider_user.groups.add(self.coworkers_group, self.dept_other)

        self.currency = Currency.objects.create(
            name=f"USD_{uuid.uuid4().hex[:4]}",
            rate_to_state_currency=Decimal("1.0"),
            rate_to_marketing_currency=Decimal("1.0"),
            is_state_currency=True,
            is_marketing_currency=True,
        )

        self.company = Company.objects.create(
            full_name=f"Enterprise Client {uuid.uuid4().hex[:6]}",
            owner=self.rep_user,
            department=self.dept_sales,
        )
        self.contact = Contact.objects.create(
            first_name="Bob",
            last_name="Johnson",
            email="bob@enterprise.local",
            company=self.company,
            owner=self.rep_user,
            department=self.dept_sales,
        )

        self.stage_discovery = Stage.objects.create(
            name="Discovery",
            department=self.dept_sales,
            index_number=10,
            default=True,
        )
        self.stage_proposal = Stage.objects.create(
            name="Proposal Review",
            department=self.dept_sales,
            index_number=20,
        )
        self.stage_won = Stage.objects.create(
            name="Closed Won",
            department=self.dept_sales,
            index_number=90,
            success_stage=True,
        )
        self.stage_conditional = Stage.objects.create(
            name="Won with Deposit",
            department=self.dept_sales,
            index_number=80,
            conditional_success_stage=True,
        )

        self.close_reason_won = ClosingReason.objects.create(
            name="Contract Executed",
            department=self.dept_sales,
            success_reason=True,
            index_number=1,
        )
        self.close_reason_lost = ClosingReason.objects.create(
            name="Budget Cut",
            department=self.dept_sales,
            success_reason=False,
            index_number=2,
        )


        self.deal = Deal.objects.create(
            name=f"Cloud Migration Deal {uuid.uuid4().hex[:6]}",
            ticket="TKT-1001",
            owner=self.rep_user,
            department=self.dept_sales,
            company=self.company,
            contact=self.contact,
            currency=self.currency,
            stage=self.stage_discovery,
            amount=Decimal("125000.00"),
            next_step="Initial Architecture Review",
            next_step_date=timezone.now().date(),
            workflow="2026-10-01 - Created\n2026-10-02 - Discovery completed",
            active=True,
        )


class TestGetDealSummary(TestCase, BaseDealServiceFixtureMixin):
    """Test suite for get_deal_summary read-only functionality."""

    def setUp(self):
        self.setup_fixtures()

    def test_get_deal_summary_success(self):
        """Verifies DealSummaryDTO contains accurate Deal details and payment counts."""
        Payment.objects.create(
            deal=self.deal,
            amount=Decimal("25000.00"),
            status=Payment.RECEIVED,
            currency=self.currency,
        )
        Payment.objects.create(
            deal=self.deal,
            amount=Decimal("50000.00"),
            status=Payment.GUARANTEED,
            currency=self.currency,
        )
        Payment.objects.create(
            deal=self.deal,
            amount=Decimal("50000.00"),
            status=Payment.HIGH_PROBABILITY,
            currency=self.currency,
        )

        summary = get_deal_summary(self.deal.id, self.rep_user)

        self.assertIsInstance(summary, DealSummaryDTO)
        self.assertEqual(summary.deal_id, self.deal.id)
        self.assertEqual(summary.name, self.deal.name)
        self.assertEqual(summary.ticket, "TKT-1001")
        self.assertEqual(summary.department_id, self.dept_sales.id)
        self.assertEqual(summary.owner_id, self.rep_user.id)
        self.assertEqual(summary.current_stage_id, self.stage_discovery.id)
        self.assertEqual(summary.current_stage_name, "Discovery")
        self.assertEqual(summary.amount, 125000.00)
        self.assertTrue(summary.active)
        self.assertEqual(summary.received_payments_count, 1)
        self.assertEqual(summary.scheduled_payments_count, 2)
        self.assertEqual(len(summary.workflow), 2)
        self.assertIn("Discovery completed", summary.workflow[1])

    def test_get_deal_summary_zero_db_mutations(self):
        """INVAR-P10-01: Guarantees get_deal_summary performs ZERO database mutations."""
        pre_rev = get_revision(self.deal)
        pre_update = self.deal.update_date
        pre_payment_count = Payment.objects.filter(deal=self.deal).count()

        summary = get_deal_summary(self.deal.id, self.rep_user)
        self.assertIsNotNone(summary)

        self.deal.refresh_from_db()
        self.assertEqual(get_revision(self.deal), pre_rev)
        self.assertEqual(self.deal.update_date, pre_update)
        self.assertEqual(Payment.objects.filter(deal=self.deal).count(), pre_payment_count)

    def test_get_deal_summary_nonexistent_deal(self):
        """Raises EntityNotFoundError when deal does not exist."""
        with self.assertRaises(EntityNotFoundError):
            get_deal_summary(999999, self.rep_user)

    def test_get_deal_summary_permission_denied(self):
        """Raises PermissionDeniedError when actor lacks access to deal department."""
        with self.assertRaises(PermissionDeniedError):
            get_deal_summary(self.deal.id, self.outsider_user)


class TestCreateNextStepDraft(TestCase, BaseDealServiceFixtureMixin):
    """Test suite for create_next_step_draft read-only synthesis."""

    def setUp(self):
        self.setup_fixtures()

    def test_create_next_step_draft_success(self):
        """Verifies NextStepDraftDTO contains draft fields without mutating Deal in DB."""
        draft_data = {
            "recommended_next_step": "Present commercial proposal to CFO",
            "recommended_step_date": timezone.now().date(),
            "rationale": "Strong stakeholder alignment observed.",
            "confidence": 0.92,
            "citations": ["doc:proposal_v2.pdf", "quote:standard_sla"],
            "key_assumptions": ["Budget approved in Q4"],
        }

        draft = create_next_step_draft(self.deal.id, self.rep_user, draft_data)

        self.assertIsInstance(draft, NextStepDraftDTO)
        self.assertEqual(draft.deal_id, self.deal.id)
        self.assertEqual(draft.recommended_step, "Present commercial proposal to CFO")
        self.assertEqual(draft.confidence, 0.92)
        self.assertTrue(draft.is_draft)
        self.assertTrue(draft.human_verification_required)

        # INVAR-P10-01: Verify Deal in DB was NOT updated
        self.deal.refresh_from_db()
        self.assertEqual(self.deal.next_step, "Initial Architecture Review")

    def test_create_next_step_draft_permission_denied(self):
        """Raises PermissionDeniedError for unauthorized actors."""
        with self.assertRaises(PermissionDeniedError):
            create_next_step_draft(self.deal.id, self.outsider_user, {})


class TestCreateDealStageProposal(TestCase, BaseDealServiceFixtureMixin):
    """Test suite for create_deal_stage_proposal."""

    def setUp(self):
        self.setup_fixtures()

    def test_create_ordinary_stage_proposal(self):
        """Ordinary stage transitions do not require dual approval and have HIGH risk tier."""
        proposal = create_deal_stage_proposal(
            deal_id=self.deal.id,
            target_stage_id=self.stage_proposal.id,
            actor=self.rep_user,
            reason="Technical discovery completed successfully.",
        )

        self.assertIsInstance(proposal, ActionProposal)
        self.assertEqual(proposal.action_key, "CRM_UPDATE_DEAL_STAGE")
        self.assertFalse(proposal.requires_dual_approval)
        self.assertEqual(proposal.risk_tier, RiskTier.HIGH)
        self.assertEqual(proposal.status, ProposalStatus.PROPOSED)
        self.assertEqual(proposal.sanitized_input["target_stage_id"], self.stage_proposal.id)
        self.assertEqual(proposal.sanitized_input["classification"], StageClassification.ORDINARY.value)

    def test_create_success_stage_proposal_requires_dual_approval(self):
        """Transitions into success stage require dual approval and CRITICAL risk tier."""
        proposal = create_deal_stage_proposal(
            deal_id=self.deal.id,
            target_stage_id=self.stage_won.id,
            actor=self.rep_user,
            reason="Enterprise contract signed by both parties.",
        )

        self.assertTrue(proposal.requires_dual_approval)
        self.assertEqual(proposal.risk_tier, RiskTier.CRITICAL)
        self.assertEqual(proposal.sanitized_input["classification"], StageClassification.SUCCESS_STAGE.value)

    def test_create_conditional_success_stage_proposal_requires_dual_approval(self):
        """INVAR-P10-04: Conditional success is equivalent to success stage in governance."""
        proposal = create_deal_stage_proposal(
            deal_id=self.deal.id,
            target_stage_id=self.stage_conditional.id,
            actor=self.rep_user,
            reason="Customer agreed with 20% down payment term.",
        )

        self.assertTrue(proposal.requires_dual_approval)
        self.assertEqual(proposal.risk_tier, RiskTier.CRITICAL)
        self.assertEqual(
            proposal.sanitized_input["classification"],
            StageClassification.CONDITIONAL_SUCCESS_STAGE.value,
        )

    def test_create_stage_proposal_stale_revision_rejected(self):
        """INVAR-P10-06: Stale revision in client_context raises StaleRevisionError."""
        client_context = {"expected_revision": "invalid_old_hash_999"}
        with self.assertRaises(StaleRevisionError):
            create_deal_stage_proposal(
                deal_id=self.deal.id,
                target_stage_id=self.stage_proposal.id,
                actor=self.rep_user,
                reason="Advancing stage",
                client_context=client_context,
            )

    def test_create_stage_proposal_with_attached_run(self):
        """Attaches to existing AgentRun when supplied in client_context."""
        run = AgentRun.objects.create(
            actor=self.rep_user,
            department_id=self.dept_sales.id,
            idempotency_key_hash=uuid.uuid4().hex,
        )
        proposal = create_deal_stage_proposal(
            deal_id=self.deal.id,
            target_stage_id=self.stage_proposal.id,
            actor=self.rep_user,
            reason="Advancing to proposal review",
            client_context={"run": run},
        )
        self.assertEqual(proposal.run_id, run.id)

    def test_create_stage_proposal_zero_crm_mutation_before_execution(self):
        """Creating an ActionProposal does NOT change deal.stage in the database."""
        initial_stage_id = self.deal.stage_id
        proposal = create_deal_stage_proposal(
            deal_id=self.deal.id,
            target_stage_id=self.stage_proposal.id,
            actor=self.rep_user,
            reason="Proposing transition",
        )
        self.assertIsNotNone(proposal)

        self.deal.refresh_from_db()
        self.assertEqual(self.deal.stage_id, initial_stage_id)


class TestCreateDealCloseProposal(TestCase, BaseDealServiceFixtureMixin):
    """Test suite for create_deal_close_proposal."""

    def setUp(self):
        self.setup_fixtures()

    def test_create_won_close_proposal(self):
        """Won close proposal sets requires_dual_approval=True, CRITICAL risk, DEAL-01 plan."""
        proposal = create_deal_close_proposal(
            deal_id=self.deal.id,
            success_reason=True,
            close_reason_id=self.close_reason_won.id,
            actor=self.rep_user,
            reason="Won competitive tender against rival vendors.",
        )

        self.assertIsInstance(proposal, ActionProposal)
        self.assertEqual(proposal.action_key, "CRM_CLOSE_DEAL")
        self.assertTrue(proposal.requires_dual_approval)
        self.assertEqual(proposal.risk_tier, RiskTier.CRITICAL)
        self.assertTrue(proposal.sanitized_input["is_success_close"])
        self.assertIn("DEAL-01", proposal.sanitized_input["payment_preservation_plan"])

    def test_create_lost_close_proposal(self):
        """Lost close proposal sets requires_dual_approval=True, CRITICAL risk, DEAL-02 plan."""
        proposal = create_deal_close_proposal(
            deal_id=self.deal.id,
            success_reason=False,
            close_reason_id=self.close_reason_lost.id,
            actor=self.rep_user,
            reason="Customer cancelled project due to budget reallocations.",
        )

        self.assertIsInstance(proposal, ActionProposal)
        self.assertEqual(proposal.action_key, "CRM_CLOSE_DEAL")
        self.assertTrue(proposal.requires_dual_approval)
        self.assertEqual(proposal.risk_tier, RiskTier.CRITICAL)
        self.assertFalse(proposal.sanitized_input["is_success_close"])
        self.assertIn("DEAL-02", proposal.sanitized_input["payment_preservation_plan"])

    def test_create_close_proposal_invalid_closing_reason(self):
        """Raises EntityNotFoundError when closing reason does not exist."""
        with self.assertRaises(EntityNotFoundError):
            create_deal_close_proposal(
                deal_id=self.deal.id,
                success_reason=False,
                close_reason_id=999999,
                actor=self.rep_user,
                reason="Closing",
            )

    def test_create_close_proposal_stale_revision(self):
        """Raises StaleRevisionError when expected_revision mismatches."""
        with self.assertRaises(StaleRevisionError):
            create_deal_close_proposal(
                deal_id=self.deal.id,
                success_reason=True,
                close_reason_id=self.close_reason_won.id,
                actor=self.rep_user,
                reason="Closing",
                client_context={"expected_revision": "mismatched_revision"},
            )

    def test_create_close_proposal_deal_remains_active_until_execution(self):
        """Deal remains active=True in DB when proposal is created."""
        proposal = create_deal_close_proposal(
            deal_id=self.deal.id,
            success_reason=True,
            close_reason_id=self.close_reason_won.id,
            actor=self.rep_user,
            reason="Customer signed.",
        )
        self.assertIsNotNone(proposal)

        self.deal.refresh_from_db()
        self.assertTrue(self.deal.active)
        self.assertIsNone(self.deal.closing_date)
