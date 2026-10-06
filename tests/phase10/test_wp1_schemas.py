"""
Unit and Integration Tests for Phase 10 WP1:
- Enums: ProposalStatus.PARTIALLY_APPROVED, ApprovalRole, StageClassification
- ProposalApproval Model: fields, constraints, reverse relation, cascade/protect rules
- Dual-Approval Invariants: Anti self-approval (INVAR-P10-01/INVAR-P10-03)
- Migration Verification: 0005_phase10_deal_guidance_dual_approval
- Pydantic V2 DTOs: DealSummaryDTO, NextStepDraftDTO, DealStageProposalDTO, DealCloseProposalDTO
"""

from datetime import datetime, timezone as dt_timezone
from decimal import Decimal
import hashlib
import uuid

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.db import IntegrityError
from django.db.models import ProtectedError
from django.db.migrations.recorder import MigrationRecorder
from django.test import TestCase, TransactionTestCase
from django.utils import timezone
from pydantic import ValidationError

from agent_runtime.models import (
    ActionProposal,
    AgentRun,
    ApprovalRole,
    ProposalApproval,
    ProposalStatus,
    RiskTier,
    RunStatus,
    StageClassification,
)
import agent_runtime.models as models_pkg
import agent_runtime.dto as dto_pkg
from agent_runtime.dto.deal_guidance_dtos import (
    DealCloseProposalDTO,
    DealStageProposalDTO,
    DealSummaryDTO,
    NextStepDraftDTO,
)
from common.models import Department
from crm.models import Company, Contact, Currency, Deal, Stage

User = get_user_model()


class TestPhase10Enums(TestCase):
    """Tests for Phase 10 Enums."""

    def test_proposal_status_partially_approved_exists(self):
        """Verify PARTIALLY_APPROVED exists in ProposalStatus with correct value and label."""
        self.assertEqual(ProposalStatus.PARTIALLY_APPROVED, "PARTIALLY_APPROVED")
        self.assertEqual(ProposalStatus.PARTIALLY_APPROVED.value, "PARTIALLY_APPROVED")
        self.assertIn("PARTIALLY_APPROVED", ProposalStatus.values)
        choices_dict = dict(ProposalStatus.choices)
        self.assertIn("PARTIALLY_APPROVED", choices_dict)
        self.assertEqual(str(choices_dict["PARTIALLY_APPROVED"]), "Partially Approved")

    def test_approval_role_enum_choices(self):
        """Verify ApprovalRole has CHIEF, RECORD_OWNER, and ADMIN with correct values."""
        self.assertEqual(ApprovalRole.CHIEF, "CHIEF")
        self.assertEqual(ApprovalRole.RECORD_OWNER, "RECORD_OWNER")
        self.assertEqual(ApprovalRole.ADMIN, "ADMIN")
        self.assertEqual(set(ApprovalRole.values), {"CHIEF", "RECORD_OWNER", "ADMIN"})

        choices_dict = dict(ApprovalRole.choices)
        self.assertEqual(str(choices_dict["CHIEF"]), "Chief")
        self.assertEqual(str(choices_dict["RECORD_OWNER"]), "Record Owner")
        self.assertEqual(str(choices_dict["ADMIN"]), "Admin")

    def test_stage_classification_enum_choices(self):
        """Verify StageClassification has ORDINARY, SUCCESS_STAGE, CONDITIONAL_SUCCESS_STAGE."""
        self.assertEqual(StageClassification.ORDINARY, "ORDINARY")
        self.assertEqual(StageClassification.SUCCESS_STAGE, "SUCCESS_STAGE")
        self.assertEqual(StageClassification.CONDITIONAL_SUCCESS_STAGE, "CONDITIONAL_SUCCESS_STAGE")
        self.assertEqual(
            set(StageClassification.values),
            {"ORDINARY", "SUCCESS_STAGE", "CONDITIONAL_SUCCESS_STAGE"},
        )

        choices_dict = dict(StageClassification.choices)
        self.assertEqual(str(choices_dict["ORDINARY"]), "Ordinary")
        self.assertEqual(str(choices_dict["SUCCESS_STAGE"]), "Success Stage")
        self.assertEqual(str(choices_dict["CONDITIONAL_SUCCESS_STAGE"]), "Conditional Success Stage")

    def test_enums_exported_in_models_init(self):
        """Verify ApprovalRole, StageClassification, and ProposalApproval exported in models package."""
        self.assertTrue(hasattr(models_pkg, "ApprovalRole"))
        self.assertTrue(hasattr(models_pkg, "StageClassification"))
        self.assertTrue(hasattr(models_pkg, "ProposalApproval"))
        self.assertIn("ApprovalRole", models_pkg.__all__)
        self.assertIn("StageClassification", models_pkg.__all__)
        self.assertIn("ProposalApproval", models_pkg.__all__)


class BasePhase10SetupMixin:
    """Shared fixture setup for Phase 10 Proposal test suites."""

    def setup_fixtures(self):
        self.coworkers_group, _ = Group.objects.get_or_create(name="co-workers")
        self.chiefs_group, _ = Group.objects.get_or_create(name="chiefs")
        self.dept_sales = Department.objects.create(name=f"Sales Dept P10 {uuid.uuid4().hex[:6]}")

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

        self.currency = Currency.objects.create(
            name=f"USD_{uuid.uuid4().hex[:4]}",
            rate_to_state_currency=Decimal("1.0"),
            rate_to_marketing_currency=Decimal("1.0"),
            is_state_currency=True,
            is_marketing_currency=True,
        )
        self.company = Company.objects.create(
            full_name=f"Acme Corp {uuid.uuid4().hex[:6]}",
            owner=self.rep_user,
            department=self.dept_sales,
        )
        self.contact = Contact.objects.create(
            first_name="Alice",
            last_name="Smith",
            email="alice@acme.local",
            company=self.company,
            owner=self.rep_user,
            department=self.dept_sales,
        )
        self.stage = Stage.objects.create(
            name="Qualification",
            department=self.dept_sales,
            default=True,
        )
        self.deal = Deal.objects.create(
            name=f"Big Enterprise Deal {uuid.uuid4().hex[:6]}",
            owner=self.rep_user,
            department=self.dept_sales,
            company=self.company,
            contact=self.contact,
            currency=self.currency,
            stage=self.stage,
            amount=Decimal("150000.00"),
            next_step="Executive approval",
            next_step_date=timezone.now().date(),
            active=True,
        )

        self.agent_run = AgentRun.objects.create(
            actor=self.rep_user,
            department=self.dept_sales,
            source_channel="test",
            idempotency_key_hash=hashlib.sha256(uuid.uuid4().bytes).hexdigest(),
            status=RunStatus.WAITING_HUMAN,
        )

        self.proposal = ActionProposal.objects.create(
            run=self.agent_run,
            tool_call_id=f"call_{uuid.uuid4().hex[:8]}",
            action_key="crm.update_deal_stage",
            risk_tier=RiskTier.CRITICAL,
            sanitized_input={"deal_id": self.deal.id, "target_stage_id": self.stage.id},
            status=ProposalStatus.PROPOSED,
            target=self.deal,
            target_revision="rev_1",
            revision=1,
        )


class TestProposalApprovalModel(TestCase, BasePhase10SetupMixin):
    """Test suite for ProposalApproval Model fields and behaviors."""

    def setUp(self):
        super().setUp()
        self.setup_fixtures()

    def test_proposal_approval_creation_and_defaults(self):
        """Verify ProposalApproval record creation with defaults."""
        approval = ProposalApproval.objects.create(
            proposal=self.proposal,
            approver=self.chief_user,
            approval_role=ApprovalRole.CHIEF,
            note="Approved by department chief after review.",
        )
        self.assertIsNotNone(approval.id)
        self.assertIsInstance(approval.id, uuid.UUID)
        self.assertEqual(approval.decision, "APPROVED")
        self.assertEqual(approval.approval_role, ApprovalRole.CHIEF)
        self.assertEqual(approval.note, "Approved by department chief after review.")
        self.assertIsNotNone(approval.created_at)

    def test_proposal_approval_str_representation(self):
        """Verify ProposalApproval __str__ representation contains key metadata."""
        approval = ProposalApproval.objects.create(
            proposal=self.proposal,
            approver=self.chief_user,
            approval_role=ApprovalRole.CHIEF,
            decision="APPROVED",
        )
        str_repr = str(approval)
        self.assertIn(str(approval.id), str_repr)
        self.assertIn("CHIEF", str_repr)
        self.assertIn("APPROVED", str_repr)

    def test_proposal_approval_rejected_decision(self):
        """Verify ProposalApproval can record a REJECTED decision with a rejection reason note."""
        approval = ProposalApproval.objects.create(
            proposal=self.proposal,
            approver=self.rep_user,
            approval_role=ApprovalRole.RECORD_OWNER,
            decision="REJECTED",
            note="Customer requested quote revision before signing.",
        )
        self.assertEqual(approval.decision, "REJECTED")
        self.assertEqual(approval.note, "Customer requested quote revision before signing.")

    def test_proposal_approval_cascade_on_proposal_delete(self):
        """Verify ProposalApproval is deleted when the parent ActionProposal is deleted (CASCADE)."""
        approval = ProposalApproval.objects.create(
            proposal=self.proposal,
            approver=self.chief_user,
            approval_role=ApprovalRole.CHIEF,
        )
        approval_id = approval.id
        self.proposal.delete()
        self.assertFalse(ProposalApproval.objects.filter(id=approval_id).exists())

    def test_proposal_approval_protect_on_approver_delete(self):
        """Verify approver user cannot be deleted while referenced by ProposalApproval (PROTECT)."""
        ProposalApproval.objects.create(
            proposal=self.proposal,
            approver=self.chief_user,
            approval_role=ApprovalRole.CHIEF,
        )
        with self.assertRaises(ProtectedError):
            self.chief_user.delete()

    def test_action_proposal_reverse_relation_approvals(self):
        """Verify ActionProposal reverse relation 'approvals' accesses related ProposalApproval records."""
        self.assertEqual(self.proposal.approvals.count(), 0)

        approval_chief = ProposalApproval.objects.create(
            proposal=self.proposal,
            approver=self.chief_user,
            approval_role=ApprovalRole.CHIEF,
        )
        approval_rep = ProposalApproval.objects.create(
            proposal=self.proposal,
            approver=self.rep_user,
            approval_role=ApprovalRole.RECORD_OWNER,
        )

        self.assertEqual(self.proposal.approvals.count(), 2)
        approvals = list(self.proposal.approvals.all())
        self.assertIn(approval_chief, approvals)
        self.assertIn(approval_rep, approvals)

    def test_action_proposal_supports_partially_approved_status(self):
        """Verify ActionProposal status can be set to PARTIALLY_APPROVED and saved to DB."""
        self.proposal.status = ProposalStatus.PARTIALLY_APPROVED
        self.proposal.save(update_fields=["status"])
        self.proposal.refresh_from_db()
        self.assertEqual(self.proposal.status, ProposalStatus.PARTIALLY_APPROVED)


class TestProposalApprovalConstraints(TransactionTestCase, BasePhase10SetupMixin):
    """
    Test suite for database unique constraints and anti-self-approval enforcement.
    Uses TransactionTestCase to properly verify PostgreSQL/database level constraint rollbacks.
    """

    def setUp(self):
        super().setUp()
        self.setup_fixtures()

    def test_uq_proposal_approver_user_anti_self_approval(self):
        """
        INVAR-P10-01 / INVAR-P10-03 Anti Self-Approval Constraint:
        Same user CANNOT sign twice on the same proposal under different roles.
        UniqueConstraint(fields=['proposal', 'approver']) strictly prevents this at DB level.
        """
        # First signature by chief_user as CHIEF succeeds
        ProposalApproval.objects.create(
            proposal=self.proposal,
            approver=self.chief_user,
            approval_role=ApprovalRole.CHIEF,
            decision="APPROVED",
        )

        # Attempted second signature by SAME chief_user as RECORD_OWNER must raise IntegrityError
        with self.assertRaises(IntegrityError):
            ProposalApproval.objects.create(
                proposal=self.proposal,
                approver=self.chief_user,
                approval_role=ApprovalRole.RECORD_OWNER,
                decision="APPROVED",
            )

    def test_uq_proposal_approver_role_duplicate_prevention(self):
        """
        UniqueConstraint(fields=['proposal', 'approver', 'approval_role']) prevents
        the exact same user from submitting duplicate approval under the same role.
        """
        ProposalApproval.objects.create(
            proposal=self.proposal,
            approver=self.chief_user,
            approval_role=ApprovalRole.CHIEF,
            decision="APPROVED",
        )

        with self.assertRaises(IntegrityError):
            ProposalApproval.objects.create(
                proposal=self.proposal,
                approver=self.chief_user,
                approval_role=ApprovalRole.CHIEF,
                decision="APPROVED",
            )

    def test_two_independent_approvers_can_approve_same_proposal(self):
        """
        INVAR-P10-01 Happy Path:
        Two DISTINCT users (Chief and Record Owner) can both approve the same proposal.
        """
        chief_approval = ProposalApproval.objects.create(
            proposal=self.proposal,
            approver=self.chief_user,
            approval_role=ApprovalRole.CHIEF,
            decision="APPROVED",
            note="Chief approval granted.",
        )
        owner_approval = ProposalApproval.objects.create(
            proposal=self.proposal,
            approver=self.rep_user,
            approval_role=ApprovalRole.RECORD_OWNER,
            decision="APPROVED",
            note="Deal owner approval confirmed.",
        )

        self.assertIsNotNone(chief_approval.id)
        self.assertIsNotNone(owner_approval.id)
        self.assertNotEqual(chief_approval.approver_id, owner_approval.approver_id)
        self.assertEqual(self.proposal.approvals.count(), 2)

    def test_admin_can_approve_as_third_independent_approver(self):
        """
        Admin can act as a third distinct approver on the same proposal without constraint violation.
        """
        ProposalApproval.objects.create(
            proposal=self.proposal,
            approver=self.chief_user,
            approval_role=ApprovalRole.CHIEF,
        )
        ProposalApproval.objects.create(
            proposal=self.proposal,
            approver=self.rep_user,
            approval_role=ApprovalRole.RECORD_OWNER,
        )
        admin_approval = ProposalApproval.objects.create(
            proposal=self.proposal,
            approver=self.admin_user,
            approval_role=ApprovalRole.ADMIN,
            note="Superoperator override/audit sign-off.",
        )
        self.assertEqual(self.proposal.approvals.count(), 3)
        self.assertEqual(admin_approval.approval_role, ApprovalRole.ADMIN)


class TestMigrationVerification(TestCase):
    """Verify Phase 10 migration execution and registration."""

    def test_migration_0005_applied_in_database(self):
        """Verify 0005_phase10_deal_guidance_dual_approval is recorded as applied."""
        applied = MigrationRecorder.Migration.objects.filter(
            app="agent_runtime",
            name="0005_phase10_deal_guidance_dual_approval",
        ).exists()
        self.assertTrue(applied, "Migration 0005_phase10_deal_guidance_dual_approval must be applied!")

    def test_proposal_approval_table_queryable(self):
        """Verify ProposalApproval table is active and queryable."""
        count = ProposalApproval.objects.count()
        self.assertGreaterEqual(count, 0)


class TestDealSummaryDTO(TestCase):
    """Test suite for DealSummaryDTO (INVAR-P10-01 read-only deal snapshot)."""

    def test_deal_summary_dto_valid_creation(self):
        """Verify DealSummaryDTO instantiates with valid data."""
        now = datetime.now(dt_timezone.utc)
        dto = DealSummaryDTO(
            deal_id=101,
            name="Acme Renewal Q4",
            ticket="DEAL-101",
            department_id=1,
            owner_id=5,
            owner_name="John Sales",
            current_stage_id=2,
            current_stage_name="Proposal Sent",
            amount=75000.0,
            currency="USD",
            active=True,
            created_at=now,
            workflow=["Stage moved to Proposal Sent"],
            received_payments_count=1,
            scheduled_payments_count=2,
        )
        self.assertEqual(dto.deal_id, 101)
        self.assertEqual(dto.name, "Acme Renewal Q4")
        self.assertFalse(dto.is_won)
        self.assertFalse(dto.is_closed)
        self.assertEqual(dto.received_payments_count, 1)
        self.assertEqual(dto.scheduled_payments_count, 2)

    def test_deal_summary_dto_is_won_and_is_closed_properties(self):
        """Verify is_won and is_closed helper properties."""
        now = datetime.now(dt_timezone.utc)
        # Won deal
        won_dto = DealSummaryDTO(
            deal_id=102,
            name="Won Deal",
            department_id=1,
            current_stage_id=5,
            current_stage_name="Won",
            active=False,
            win_closing_date=now,
            closing_date=now,
        )
        self.assertTrue(won_dto.is_won)
        self.assertTrue(won_dto.is_closed)

    def test_deal_summary_dto_frozen_immutability(self):
        """Verify DealSummaryDTO is immutable (frozen=True)."""
        dto = DealSummaryDTO(
            deal_id=103,
            name="Immutable Deal",
            department_id=1,
            current_stage_id=1,
            current_stage_name="Lead",
        )
        with self.assertRaises(ValidationError):
            dto.name = "Mutated Name"

    def test_deal_summary_dto_extra_fields_forbidden(self):
        """Verify extra fields are forbidden (extra='forbid')."""
        with self.assertRaises(ValidationError):
            DealSummaryDTO(
                deal_id=104,
                name="Extra Field Deal",
                department_id=1,
                current_stage_id=1,
                current_stage_name="Lead",
                unauthorized_mutation="malicious",
            )


class TestNextStepDraftDTO(TestCase):
    """Test suite for NextStepDraftDTO (strictly draft and human verification required)."""

    def test_next_step_draft_dto_valid_creation(self):
        """Verify valid creation with default invariants."""
        dto = NextStepDraftDTO(
            deal_id=201,
            proposed_action="SCHEDULE_TECHNICAL_DEMO",
            recommended_step="Schedule deep-dive demo with Lead Architect.",
            rationale="Client requested security compliance details.",
            confidence=0.88,
            citations=["policy://compliance/v2", "doc://demo-guidelines"],
            key_assumptions=["Client architecture team is available this week"],
        )
        self.assertEqual(dto.deal_id, 201)
        self.assertTrue(dto.is_draft)
        self.assertTrue(dto.human_verification_required)
        self.assertEqual(dto.confidence, 0.88)

    def test_next_step_draft_dto_strictly_requires_is_draft_true(self):
        """INVAR-P10-01: NextStepDraftDTO raises ValidationError if is_draft is False."""
        with self.assertRaises(ValidationError) as ctx:
            NextStepDraftDTO(
                deal_id=202,
                proposed_action="AUTO_EXECUTE",
                recommended_step="Auto-execute next step.",
                rationale="Bypassing draft state.",
                is_draft=False,
            )
        self.assertIn("is_draft must strictly be True", str(ctx.exception))

    def test_next_step_draft_dto_strictly_requires_human_verification_true(self):
        """NextStepDraftDTO raises ValidationError if human_verification_required is False."""
        with self.assertRaises(ValidationError) as ctx:
            NextStepDraftDTO(
                deal_id=203,
                proposed_action="AUTO_EXECUTE",
                recommended_step="Auto-execute next step.",
                rationale="No verification needed.",
                human_verification_required=False,
            )
        self.assertIn("human_verification_required must strictly be True", str(ctx.exception))

    def test_next_step_draft_dto_empty_strings_rejected(self):
        """Verify empty or whitespace strings are rejected."""
        with self.assertRaises(ValidationError):
            NextStepDraftDTO(
                deal_id=204,
                proposed_action="   ",
                recommended_step="Valid step",
                rationale="Valid rationale",
            )

    def test_next_step_draft_dto_frozen_immutability(self):
        """Verify NextStepDraftDTO is frozen."""
        dto = NextStepDraftDTO(
            deal_id=205,
            proposed_action="CALL_CUSTOMER",
            recommended_step="Call customer tomorrow.",
            rationale="Follow-up due.",
        )
        with self.assertRaises(ValidationError):
            dto.confidence = 0.99


class TestDealStageProposalDTO(TestCase):
    """Test suite for DealStageProposalDTO with server-side authoritative classification."""

    def test_deal_stage_proposal_dto_ordinary_stage(self):
        """Verify Ordinary stage proposal can have requires_dual_approval=False and HIGH risk."""
        dto = DealStageProposalDTO(
            deal_id=301,
            current_stage_id=1,
            target_stage_id=2,
            reason="Proposal delivered to client stakeholder.",
            proposed_classification=StageClassification.ORDINARY,
            requires_dual_approval=False,
            risk_tier=RiskTier.HIGH,
            confidence=0.92,
        )
        self.assertEqual(dto.proposed_classification, StageClassification.ORDINARY)
        self.assertFalse(dto.requires_dual_approval)
        self.assertEqual(dto.risk_tier, RiskTier.HIGH)

    def test_deal_stage_proposal_dto_success_stage_enforces_dual_approval(self):
        """
        INVAR-P10-04: Transition to SUCCESS_STAGE strictly mandates
        requires_dual_approval=True and risk_tier=CRITICAL.
        """
        # Valid creation with requires_dual_approval=True and risk_tier=CRITICAL
        valid_dto = DealStageProposalDTO(
            deal_id=302,
            current_stage_id=3,
            target_stage_id=5,
            reason="All contracts signed and countersigned.",
            proposed_classification=StageClassification.SUCCESS_STAGE,
            requires_dual_approval=True,
            risk_tier=RiskTier.CRITICAL,
        )
        self.assertTrue(valid_dto.requires_dual_approval)
        self.assertEqual(valid_dto.risk_tier, RiskTier.CRITICAL)

        # Fails when requires_dual_approval is False
        with self.assertRaises(ValidationError) as ctx:
            DealStageProposalDTO(
                deal_id=303,
                current_stage_id=3,
                target_stage_id=5,
                reason="Client gave verbal confirmation.",
                proposed_classification=StageClassification.SUCCESS_STAGE,
                requires_dual_approval=False,
                risk_tier=RiskTier.CRITICAL,
            )
        self.assertIn("requires_dual_approval must be True", str(ctx.exception))

        # Fails when risk_tier is not CRITICAL
        with self.assertRaises(ValidationError) as ctx:
            DealStageProposalDTO(
                deal_id=304,
                current_stage_id=3,
                target_stage_id=5,
                reason="Contracts signed.",
                proposed_classification=StageClassification.SUCCESS_STAGE,
                requires_dual_approval=True,
                risk_tier=RiskTier.HIGH,
            )
        self.assertIn("risk_tier must be CRITICAL", str(ctx.exception))

    def test_deal_stage_proposal_dto_conditional_success_enforces_dual_approval(self):
        """
        INVAR-P10-04: CONDITIONAL_SUCCESS_STAGE is governed identically to SUCCESS_STAGE.
        Mandates requires_dual_approval=True and risk_tier=CRITICAL.
        """
        valid_dto = DealStageProposalDTO(
            deal_id=305,
            current_stage_id=3,
            target_stage_id=4,
            reason="Contract signed with trial-period fulfillment condition.",
            proposed_classification=StageClassification.CONDITIONAL_SUCCESS_STAGE,
            requires_dual_approval=True,
            risk_tier=RiskTier.CRITICAL,
        )
        self.assertTrue(valid_dto.requires_dual_approval)
        self.assertEqual(valid_dto.risk_tier, RiskTier.CRITICAL)

        with self.assertRaises(ValidationError) as ctx:
            DealStageProposalDTO(
                deal_id=306,
                current_stage_id=3,
                target_stage_id=4,
                reason="Conditional agreement signed.",
                proposed_classification=StageClassification.CONDITIONAL_SUCCESS_STAGE,
                requires_dual_approval=False,
                risk_tier=RiskTier.CRITICAL,
            )
        self.assertIn("requires_dual_approval must be True", str(ctx.exception))

    def test_deal_stage_proposal_dto_same_stage_transition_rejected(self):
        """Target stage cannot be identical to current stage."""
        with self.assertRaises(ValidationError) as ctx:
            DealStageProposalDTO(
                deal_id=307,
                current_stage_id=2,
                target_stage_id=2,
                reason="Refreshing same stage.",
                proposed_classification=StageClassification.ORDINARY,
                requires_dual_approval=False,
            )
        self.assertIn("target_stage_id must be different from current_stage_id", str(ctx.exception))

    def test_deal_stage_proposal_dto_empty_reason_rejected(self):
        """Reason must not be empty or whitespace only."""
        with self.assertRaises(ValidationError):
            DealStageProposalDTO(
                deal_id=308,
                current_stage_id=1,
                target_stage_id=2,
                reason="   ",
                proposed_classification=StageClassification.ORDINARY,
            )


class TestDealCloseProposalDTO(TestCase):
    """Test suite for DealCloseProposalDTO (terminal close proposals)."""

    def test_deal_close_proposal_dto_valid_won_close(self):
        """Verify closing a deal as Won with valid payment preservation plan."""
        dto = DealCloseProposalDTO(
            deal_id=401,
            closing_reason_id=1,
            closing_reason_name="Contract Signed & Delivered",
            is_success_close=True,
            close_reason="Formal procurement approval received.",
            payment_preservation_plan="DEAL-01: Won closing does not alter payment status; treasury independently handles incoming invoice.",
            requires_dual_approval=True,
            risk_tier=RiskTier.CRITICAL,
            confidence=0.95,
        )
        self.assertEqual(dto.deal_id, 401)
        self.assertTrue(dto.is_success_close)
        self.assertTrue(dto.requires_dual_approval)
        self.assertEqual(dto.risk_tier, RiskTier.CRITICAL)
        self.assertIn("DEAL-01", dto.payment_preservation_plan)

    def test_deal_close_proposal_dto_valid_lost_close(self):
        """Verify closing a deal as Lost with valid DEAL-02 payment preservation plan."""
        dto = DealCloseProposalDTO(
            deal_id=402,
            closing_reason_id=2,
            closing_reason_name="Lost to Competitor",
            is_success_close=False,
            close_reason="Competitor offered lower pricing tier.",
            payment_preservation_plan="DEAL-02: Retain deposit payment p_1 (status='r'), liquidate scheduled payments p_2, p_3.",
            requires_dual_approval=True,
            risk_tier=RiskTier.CRITICAL,
        )
        self.assertFalse(dto.is_success_close)
        self.assertTrue(dto.requires_dual_approval)
        self.assertEqual(dto.risk_tier, RiskTier.CRITICAL)

    def test_deal_close_proposal_dto_strictly_requires_dual_approval(self):
        """DealCloseProposalDTO raises ValidationError if requires_dual_approval is False."""
        with self.assertRaises(ValidationError) as ctx:
            DealCloseProposalDTO(
                deal_id=403,
                closing_reason_id=2,
                is_success_close=False,
                close_reason="Client cancelled project.",
                payment_preservation_plan="Purge scheduled payments.",
                requires_dual_approval=False,
            )
        self.assertIn("requires_dual_approval must strictly be True", str(ctx.exception))

    def test_deal_close_proposal_dto_strictly_requires_critical_risk(self):
        """DealCloseProposalDTO raises ValidationError if risk_tier is not CRITICAL."""
        with self.assertRaises(ValidationError) as ctx:
            DealCloseProposalDTO(
                deal_id=404,
                closing_reason_id=1,
                is_success_close=True,
                close_reason="Won deal.",
                payment_preservation_plan="Preserve payments.",
                requires_dual_approval=True,
                risk_tier=RiskTier.HIGH,
            )
        self.assertIn("risk_tier must be CRITICAL", str(ctx.exception))

    def test_deal_close_proposal_dto_empty_preservation_plan_rejected(self):
        """Payment preservation plan cannot be empty string."""
        with self.assertRaises(ValidationError):
            DealCloseProposalDTO(
                deal_id=405,
                closing_reason_id=1,
                is_success_close=True,
                close_reason="Won deal.",
                payment_preservation_plan="   ",
                requires_dual_approval=True,
            )


class TestDTOPackageExports(TestCase):
    """Verify package level re-exports in agent_runtime.dto."""

    def test_dto_exports_in_agent_runtime_dto(self):
        """Verify all 4 Phase 10 DTOs are accessible directly from agent_runtime.dto."""
        self.assertTrue(hasattr(dto_pkg, "DealSummaryDTO"))
        self.assertTrue(hasattr(dto_pkg, "NextStepDraftDTO"))
        self.assertTrue(hasattr(dto_pkg, "DealStageProposalDTO"))
        self.assertTrue(hasattr(dto_pkg, "DealCloseProposalDTO"))
        self.assertIn("DealSummaryDTO", dto_pkg.__all__)
        self.assertIn("NextStepDraftDTO", dto_pkg.__all__)
        self.assertIn("DealStageProposalDTO", dto_pkg.__all__)
        self.assertIn("DealCloseProposalDTO", dto_pkg.__all__)
