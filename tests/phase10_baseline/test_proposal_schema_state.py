"""
Phase 10 Baseline Characterisation Tests: ActionProposal Schema & Single Approval State.
Captures the Phase 09 schema and behavior of ActionProposal and ApprovalService,
confirming single approved_by architecture and absence of dual approval prior to Phase 10.
"""

from datetime import timedelta
from decimal import Decimal
from unittest.mock import MagicMock, patch
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.test import TestCase
from django.utils import timezone

from agent_runtime.models import (
    ActionProposal,
    AgentRun,
    ProposalStatus,
    RiskTier,
    RunStatus,
)
from agent_runtime.policy.actor_context import ActorContext
from agent_runtime.services.approval import (
    ApprovalService,
    CLAIMABLE_STATUSES,
)
from agent_runtime.services.exceptions import (
    AlreadyClaimed,
    CrossDepartmentAccess,
    InsufficientPermission,
    ProposalNotClaimable,
    RevisionConflict,
)
from common.models import Department
from crm.models import Company, Contact, Currency, Deal, Stage

User = get_user_model()


class TestPhase10ProposalSchemaStateBaseline(TestCase):
    """
    Characterisation tests verifying ActionProposal schema and single-step approval lifecycle.
    """

    def setUp(self):
        super().setUp()
        self.coworkers_group, _ = Group.objects.get_or_create(name="co-workers")
        self.chiefs_group, _ = Group.objects.get_or_create(name="chiefs")
        self.dept_sales = Department.objects.create(name="Sales Dept P10 Proposal Baseline")
        self.dept_other = Department.objects.create(name="Support Dept P10 Proposal Baseline")

        # Regular sales user (non-chief, non-admin)
        self.sales_rep = User.objects.create_user(
            username="rep_p10_prop",
            email="rep@crm.local",
            password="password123",
            is_staff=True,
        )
        self.sales_rep.groups.add(self.coworkers_group)
        self.sales_rep.groups.add(self.dept_sales)
        self.sales_actor = ActorContext.from_user(self.sales_rep)

        # Department chief user
        self.chief_user = User.objects.create_user(
            username="chief_p10_prop",
            email="chief@crm.local",
            password="password123",
            is_staff=True,
        )
        self.chief_user.groups.add(self.coworkers_group)
        self.chief_user.groups.add(self.chiefs_group)
        self.chief_user.groups.add(self.dept_sales)
        self.chief_actor = ActorContext.from_user(self.chief_user)

        # Other department chief
        self.other_chief = User.objects.create_user(
            username="other_chief_p10",
            email="other_chief@crm.local",
            password="password123",
            is_staff=True,
        )
        self.other_chief.groups.add(self.coworkers_group)
        self.other_chief.groups.add(self.chiefs_group)
        self.other_chief.groups.add(self.dept_other)
        self.other_chief_actor = ActorContext.from_user(self.other_chief)

        # Superadmin user
        self.admin_user = User.objects.create_superuser(
            username="admin_p10_prop",
            email="admin@crm.local",
            password="password123",
        )
        self.admin_actor = ActorContext.from_user(self.admin_user)

        # CRM Deal target
        self.currency = Currency.objects.create(
            name="USD",
            rate_to_state_currency=Decimal("1.0"),
            rate_to_marketing_currency=Decimal("1.0"),
            is_state_currency=True,
            is_marketing_currency=True,
        )
        self.company = Company.objects.create(
            full_name="Target Enterprise P10",
            owner=self.sales_rep,
            department=self.dept_sales,
        )
        self.contact = Contact.objects.create(
            first_name="Jane",
            last_name="Doe",
            email="jane@target.local",
            company=self.company,
            owner=self.sales_rep,
            department=self.dept_sales,
        )
        self.stage = Stage.objects.create(
            name="Proposal Review",
            department=self.dept_sales,
            default=True,
        )
        self.deal = Deal.objects.create(
            name="Target Proposal Deal",
            owner=self.sales_rep,
            department=self.dept_sales,
            company=self.company,
            contact=self.contact,
            currency=self.currency,
            stage=self.stage,
            amount=Decimal("120000.00"),
            next_step="Executive approval",
            next_step_date=timezone.now().date(),
            active=True,
        )

        # Agent run
        import hashlib
        import uuid
        self.agent_run = AgentRun.objects.create(
            actor=self.sales_rep,
            department=self.dept_sales,
            source_channel="test",
            idempotency_key_hash=hashlib.sha256(uuid.uuid4().bytes).hexdigest(),
            status=RunStatus.WAITING_HUMAN,
        )

        # ActionProposal in PROPOSED state
        self.proposal = ActionProposal.objects.create(
            run=self.agent_run,
            tool_call_id="call_update_deal_baseline_01",
            action_key="crm.update_deal_stage",
            risk_tier=RiskTier.HIGH,
            sanitized_input={"deal_id": self.deal.id, "target_stage_id": self.stage.id},
            status=ProposalStatus.PROPOSED,
            target=self.deal,
            target_revision="rev_deal_init",
            revision=1,
        )

    # -------------------------------------------------------------------------
    # Schema Snapshot: Field Inventory & Single Approval Model
    # -------------------------------------------------------------------------
    def test_action_proposal_fields_snapshot(self):
        """
        Verify ActionProposal model fields inventory:
        Has single approved_by field, and NO dual approval fields exist.
        """
        field_names = {f.name for f in ActionProposal._meta.get_fields()}

        # Baseline fields that MUST exist
        expected_fields = {
            "id",
            "run",
            "tool_call_id",
            "action_key",
            "risk_tier",
            "sanitized_input",
            "evidence_revision_ids",
            "status",
            "target_content_type",
            "target_object_id",
            "target_revision",
            "approved_by",
            "claimed_by",
            "claimed_at",
            "rejected_by",
            "revision",
            "rejection_reason",
            "reconciliation_note",
            "expires_at",
            "created_at",
            "resolved_at",
        }
        for field in expected_fields:
            self.assertIn(field, field_names, f"Expected field '{field}' not found in ActionProposal")

        # approved_by is a single nullable ForeignKey to AUTH_USER_MODEL
        approved_by_field = ActionProposal._meta.get_field("approved_by")
        self.assertTrue(approved_by_field.is_relation)
        self.assertTrue(approved_by_field.null)
        self.assertTrue(approved_by_field.blank)

        # Invariant: NO dual approval fields exist in Phase 09 baseline
        prohibited_dual_fields = [
            "second_approved_by",
            "second_approved_at",
            "dual_approval_required",
            "first_approved_by",
            "first_approved_at",
            "dual_approval_status",
            "approval_step",
            "second_approver",
        ]
        for prohibited in prohibited_dual_fields:
            self.assertNotIn(
                prohibited,
                field_names,
                f"Dual approval field '{prohibited}' must not exist in Phase 09 baseline!"
            )

    def test_proposal_status_enum_snapshot(self):
        """
        Verify ProposalStatus enum values in Phase 09:
        Only 6 canonical lifecycle states exist, no dual-approval intermediate states.
        """
        expected_statuses = {
            "PROPOSED",
            "APPROVED",
            "REJECTED",
            "EXECUTED",
            "CANCELLED",
            "EXPIRED",
        }
        actual_statuses = set(ProposalStatus.values)
        self.assertEqual(actual_statuses, expected_statuses)

        # Prohibited dual approval enum choices in baseline
        self.assertNotIn("PENDING_SECOND_APPROVAL", actual_statuses)
        self.assertNotIn("PARTIALLY_APPROVED", actual_statuses)
        self.assertNotIn("FIRST_APPROVED", actual_statuses)

    # -------------------------------------------------------------------------
    # Service Snapshot: Single-Step Atomic Approval
    # -------------------------------------------------------------------------
    @patch("agent_runtime.services.approval.claim_and_execute")
    def test_approval_service_single_step_approval_happy_path(self, mock_claim_and_execute):
        """
        Verify ApprovalService completes approval in a single step:
        Directly transitions proposal.status to APPROVED, sets approved_by to actor.user,
        increments revision by 1, and immediately invokes claim_and_execute.
        """
        mock_claim_and_execute.return_value = {
            "status": "COMPLETED",
            "execution_id": "exec_p10_mock_1",
            "result_payload": {"success": True},
        }

        service = ApprovalService(sidecar_client=None)
        result = service.approve(
            proposal_id=self.proposal.id,
            actor=self.chief_actor,
            expected_revision=1,
            idempotency_key="idemp_p10_prop_01",
        )

        self.proposal.refresh_from_db()

        # Proposal directly transitions to APPROVED with single approved_by
        self.assertEqual(self.proposal.status, ProposalStatus.APPROVED)
        self.assertEqual(self.proposal.approved_by, self.chief_user)
        self.assertEqual(self.proposal.claimed_by, self.chief_user)
        self.assertIsNotNone(self.proposal.claimed_at)
        self.assertEqual(self.proposal.revision, 2)

        # Execution ledger was invoked inside the same single approval step
        mock_claim_and_execute.assert_called_once_with(
            proposal_id=self.proposal.id,
            idempotency_key="idemp_p10_prop_01",
            actor_context=self.chief_actor,
        )

    # -------------------------------------------------------------------------
    # Governance & Invariants Snapshot: Role Checks & Race Handling
    # -------------------------------------------------------------------------
    def test_approval_service_rejects_non_chief_non_admin_actor(self):
        """Regular sales representative lacks permission to approve proposals."""
        service = ApprovalService(sidecar_client=None)
        with self.assertRaises(InsufficientPermission):
            service.approve(
                proposal_id=self.proposal.id,
                actor=self.sales_actor,
                expected_revision=1,
            )

    def test_approval_service_rejects_cross_department_chief(self):
        """Chief of another department cannot approve proposals for this department."""
        service = ApprovalService(sidecar_client=None)
        with self.assertRaises(CrossDepartmentAccess):
            service.approve(
                proposal_id=self.proposal.id,
                actor=self.other_chief_actor,
                expected_revision=1,
            )

    def test_approval_service_detects_stale_revision(self):
        """Mismatched expected_revision raises RevisionConflict."""
        service = ApprovalService(sidecar_client=None)
        with self.assertRaises(RevisionConflict):
            service.approve(
                proposal_id=self.proposal.id,
                actor=self.chief_actor,
                expected_revision=999,
            )

    def test_approval_service_rejects_actively_claimed_proposal(self):
        """Active claim (<300s old) by another user raises AlreadyClaimed."""
        self.proposal.claimed_by = self.admin_user
        self.proposal.claimed_at = timezone.now() - timedelta(seconds=60)
        self.proposal.save(update_fields=["claimed_by", "claimed_at"])

        service = ApprovalService(sidecar_client=None)
        with self.assertRaises(AlreadyClaimed):
            service.approve(
                proposal_id=self.proposal.id,
                actor=self.chief_actor,
                expected_revision=1,
            )

    @patch("agent_runtime.services.approval.claim_and_execute")
    def test_approval_service_allows_reclaiming_zombie_claim(self, mock_claim):
        """Zombie claim older than 300s is allowed to be reclaimed by a new approver."""
        mock_claim.return_value = {"status": "COMPLETED"}
        self.proposal.claimed_by = self.admin_user
        self.proposal.claimed_at = timezone.now() - timedelta(seconds=350)
        self.proposal.save(update_fields=["claimed_by", "claimed_at"])

        service = ApprovalService(sidecar_client=None)
        result = service.approve(
            proposal_id=self.proposal.id,
            actor=self.chief_actor,
            expected_revision=1,
        )

        self.proposal.refresh_from_db()
        self.assertEqual(self.proposal.claimed_by, self.chief_user)
        self.assertEqual(self.proposal.approved_by, self.chief_user)
        self.assertEqual(self.proposal.status, ProposalStatus.APPROVED)
