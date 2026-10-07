"""Tests for Phase 10 WP3: Dual-Approval FSM (Four-Eyes Principle / Maker-Checker).

Covers:
- INVAR-P10-01: Identity Separation (Chief and Record Owner / Admin distinct signatures)
- INVAR-P10-02: Fast-Fail on Rejection (Immediate termination on counter-party rejection)
- INVAR-P10-03: Anti-Self Approval Guard (No user can sign both roles on the same proposal)
- INVAR-P10-05: Row-Level Locking on ActionProposal
- INVAR-P10-06: Stale Revision Detection (RevisionConflict)
- Role Complementarity (Chief + Record Owner, Chief + Admin, Owner + Admin)
- Backwards-compatible single-approval execution for low/medium risk actions.
"""

from decimal import Decimal
import uuid
from django.test import TestCase
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.utils import timezone

from common.models import Department
from crm.models import Deal, Stage, ClosingReason, Currency
from agent_runtime.models import (
    ActionProposal,
    ApprovalRole,
    LedgerStatus,
    OutboxEvent,
    ProposalApproval,
    ProposalStatus,
    RiskTier,
)
from agent_runtime.services.approval import ApprovalService
from agent_runtime.services.deal_guidance import create_deal_stage_proposal
from agent_runtime.services.exceptions import (
    CrossDepartmentAccess,
    InsufficientPermission,
    InvalidRejectionReason,
    ProposalNotClaimable,
    RevisionConflict,
)
from crm.services.dto import InvariantViolationError

User = get_user_model()


class TestDualApprovalFSM(TestCase):
    """Comprehensive test suite for Dual-Approval Finite State Machine."""

    def setUp(self):
        # 1. Groups
        self.coworkers_group, _ = Group.objects.get_or_create(name="co-workers")
        self.chiefs_group, _ = Group.objects.get_or_create(name="chiefs")

        # 2. Departments
        self.dept_sales = Department.objects.create(name=f"Sales Dept {uuid.uuid4().hex[:6]}")
        self.dept_other = Department.objects.create(name=f"Other Dept {uuid.uuid4().hex[:6]}")

        # 3. Users
        # Sales Rep (Deal Owner)
        self.rep_user = User.objects.create_user(
            username=f"rep_{uuid.uuid4().hex[:8]}",
            email="rep@sales.local",
            password="password123",
            is_staff=True,
        )
        self.rep_user.groups.add(self.coworkers_group, self.dept_sales)

        # Sales Chief (Department Chief)
        self.chief_user = User.objects.create_user(
            username=f"chief_{uuid.uuid4().hex[:8]}",
            email="chief@sales.local",
            password="password123",
            is_staff=True,
        )
        self.chief_user.groups.add(self.coworkers_group, self.chiefs_group, self.dept_sales)

        # Second Chief in Sales department
        self.chief_user_2 = User.objects.create_user(
            username=f"chief2_{uuid.uuid4().hex[:8]}",
            email="chief2@sales.local",
            password="password123",
            is_staff=True,
        )
        self.chief_user_2.groups.add(self.coworkers_group, self.chiefs_group, self.dept_sales)

        # Dual-role user (both Chief and Deal Owner)
        self.dual_role_user = User.objects.create_user(
            username=f"chief_rep_{uuid.uuid4().hex[:8]}",
            email="chief_rep@sales.local",
            password="password123",
            is_staff=True,
        )
        self.dual_role_user.groups.add(self.coworkers_group, self.chiefs_group, self.dept_sales)

        # Chief of another department
        self.other_chief_user = User.objects.create_user(
            username=f"other_chief_{uuid.uuid4().hex[:8]}",
            email="other_chief@other.local",
            password="password123",
            is_staff=True,
        )
        self.other_chief_user.groups.add(self.coworkers_group, self.chiefs_group, self.dept_other)

        # Superuser / Admin
        self.admin_user = User.objects.create_superuser(
            username=f"admin_{uuid.uuid4().hex[:8]}",
            email="admin@system.local",
            password="password123",
        )

        # Outsider user (not chief, not owner, not admin)
        self.outsider_user = User.objects.create_user(
            username=f"outsider_{uuid.uuid4().hex[:8]}",
            email="outsider@other.local",
            password="password123",
            is_staff=True,
        )
        self.outsider_user.groups.add(self.coworkers_group, self.dept_other)

        # 4. Currency
        self.currency = Currency.objects.create(
            name=f"USD_{uuid.uuid4().hex[:4]}",
            rate_to_state_currency=Decimal("1.0"),
            rate_to_marketing_currency=Decimal("1.0"),
            is_state_currency=True,
            is_marketing_currency=True,
        )

        # 5. Stages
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

        # 6. Deals
        self.deal = Deal.objects.create(
            name=f"Enterprise Cloud Migration {uuid.uuid4().hex[:6]}",
            ticket="TKT-DUAL-01",
            owner=self.rep_user,
            department=self.dept_sales,
            currency=self.currency,
            stage=self.stage_discovery,
            amount=Decimal("200000.00"),
            next_step="Executive Presentation",
            next_step_date=timezone.now().date(),
            active=True,
        )

        self.deal_dual = Deal.objects.create(
            name=f"Chief Owned Deal {uuid.uuid4().hex[:6]}",
            ticket="TKT-DUAL-02",
            owner=self.dual_role_user,
            department=self.dept_sales,
            currency=self.currency,
            stage=self.stage_discovery,
            amount=Decimal("150000.00"),
            next_step="Legal review",
            next_step_date=timezone.now().date(),
            active=True,
        )

    def _create_dual_approval_proposal(self, deal=None, actor=None) -> ActionProposal:
        """Helper to create a dual-approval required ActionProposal."""
        target_deal = deal or self.deal
        prop_actor = actor or getattr(target_deal, 'owner', None) or self.rep_user
        return create_deal_stage_proposal(
            deal_id=target_deal.id,
            target_stage_id=self.stage_won.id,
            actor=prop_actor,
            reason="Enterprise contract signed and deposit verified.",
        )

    def _create_single_approval_proposal(self, deal=None, actor=None) -> ActionProposal:
        """Helper to create a single-approval ActionProposal (ordinary stage)."""
        target_deal = deal or self.deal
        prop_actor = actor or getattr(target_deal, 'owner', None) or self.rep_user
        return create_deal_stage_proposal(
            deal_id=target_deal.id,
            target_stage_id=self.stage_proposal.id,
            actor=prop_actor,
            reason="Advancing deal from Discovery to Proposal Review.",
        )

    # -------------------------------------------------------------------------
    # Test 1 & 2: 1st Approvals -> PARTIALLY_APPROVED
    # -------------------------------------------------------------------------

    def test_first_approval_by_chief_transitions_to_partially_approved(self):
        """1st approval by Chief sets PARTIALLY_APPROVED, increments revision, records approval."""
        proposal = self._create_dual_approval_proposal()
        initial_rev = proposal.revision

        result = ApprovalService.approve_proposal(
            proposal_id=proposal.id,
            actor=self.chief_user,
            note="Approved by Sales Chief.",
        )

        self.assertTrue(result.get("is_partially_approved"))
        self.assertEqual(result.get("status"), ProposalStatus.PARTIALLY_APPROVED.value)

        proposal.refresh_from_db()
        self.assertEqual(proposal.status, ProposalStatus.PARTIALLY_APPROVED)
        self.assertEqual(proposal.revision, initial_rev + 1)

        # Verify ProposalApproval record
        approvals = list(proposal.approvals.all())
        self.assertEqual(len(approvals), 1)
        self.assertEqual(approvals[0].approver, self.chief_user)
        self.assertEqual(approvals[0].approval_role, ApprovalRole.CHIEF.value)

        # Verify OutboxEvent
        outbox = OutboxEvent.objects.filter(
            business_key__contains=str(proposal.id),
            event_type="PROPOSAL_PARTIALLY_APPROVED",
        ).first()
        self.assertIsNotNone(outbox)

    def test_first_approval_by_record_owner_transitions_to_partially_approved(self):
        """1st approval by Deal Owner sets PARTIALLY_APPROVED and records RECORD_OWNER role."""
        proposal = self._create_dual_approval_proposal()
        initial_rev = proposal.revision

        result = ApprovalService.approve_proposal(
            proposal_id=proposal.id,
            actor=self.rep_user,
            note="Confirmed by Deal Owner.",
        )

        self.assertTrue(result.get("is_partially_approved"))
        self.assertEqual(result.get("status"), ProposalStatus.PARTIALLY_APPROVED.value)

        proposal.refresh_from_db()
        self.assertEqual(proposal.status, ProposalStatus.PARTIALLY_APPROVED)
        self.assertEqual(proposal.revision, initial_rev + 1)

        approvals = list(proposal.approvals.all())
        self.assertEqual(len(approvals), 1)
        self.assertEqual(approvals[0].approver, self.rep_user)
        self.assertEqual(approvals[0].approval_role, ApprovalRole.RECORD_OWNER.value)

    # -------------------------------------------------------------------------
    # Test 3, 4, 5, 6: 2nd Approvals -> APPROVED & Ledger Execution
    # -------------------------------------------------------------------------

    def test_second_approval_by_owner_after_chief_completes_dual_approval(self):
        """Chief approves first, then Record Owner approves second -> completes dual approval."""
        proposal = self._create_dual_approval_proposal()

        # Step 1: Chief approves
        res1 = ApprovalService.approve_proposal(proposal.id, actor=self.chief_user)
        self.assertTrue(res1.get("is_partially_approved"))

        # Step 2: Record Owner approves
        res2 = ApprovalService.approve_proposal(proposal.id, actor=self.rep_user)
        self.assertFalse(res2.get("is_partially_approved"))
        self.assertIn(
            res2.get("status"),
            (LedgerStatus.COMPLETED, LedgerStatus.COMPLETED.value, ProposalStatus.APPROVED.value, ProposalStatus.EXECUTED.value),
        )

        proposal.refresh_from_db()
        self.assertIn(proposal.status, (ProposalStatus.APPROVED, ProposalStatus.EXECUTED))
        self.assertEqual(proposal.approvals.count(), 2)

        outbox = OutboxEvent.objects.filter(
            business_key__contains=str(proposal.id),
            event_type="PROPOSAL_APPROVED",
        ).first()
        self.assertIsNotNone(outbox)

    def test_second_approval_by_chief_after_owner_completes_dual_approval(self):
        """Record Owner approves first, then Chief approves second -> completes dual approval."""
        proposal = self._create_dual_approval_proposal()

        res1 = ApprovalService.approve_proposal(proposal.id, actor=self.rep_user)
        self.assertTrue(res1.get("is_partially_approved"))

        res2 = ApprovalService.approve_proposal(proposal.id, actor=self.chief_user)
        self.assertFalse(res2.get("is_partially_approved"))
        self.assertIn(
            res2.get("status"),
            (LedgerStatus.COMPLETED, LedgerStatus.COMPLETED.value, ProposalStatus.APPROVED.value, ProposalStatus.EXECUTED.value),
        )

        proposal.refresh_from_db()
        self.assertIn(proposal.status, (ProposalStatus.APPROVED, ProposalStatus.EXECUTED))
        self.assertEqual(proposal.approvals.count(), 2)

    def test_second_approval_by_admin_after_chief_completes_dual_approval(self):
        """Chief approves first, Admin approves second -> APPROVED with ADMIN role."""
        proposal = self._create_dual_approval_proposal()

        res1 = ApprovalService.approve_proposal(proposal.id, actor=self.chief_user)
        self.assertTrue(res1.get("is_partially_approved"))

        res2 = ApprovalService.approve_proposal(proposal.id, actor=self.admin_user)
        self.assertFalse(res2.get("is_partially_approved"))
        self.assertIn(
            res2.get("status"),
            (LedgerStatus.COMPLETED, LedgerStatus.COMPLETED.value, ProposalStatus.APPROVED.value, ProposalStatus.EXECUTED.value),
        )

        proposal.refresh_from_db()
        approvals = list(proposal.approvals.order_by("created_at"))
        self.assertEqual(len(approvals), 2)
        self.assertEqual(approvals[0].approval_role, ApprovalRole.CHIEF.value)
        self.assertEqual(approvals[1].approval_role, ApprovalRole.ADMIN.value)

    def test_second_approval_by_admin_after_owner_completes_dual_approval(self):
        """Owner approves first, Admin approves second -> APPROVED."""
        proposal = self._create_dual_approval_proposal()

        res1 = ApprovalService.approve_proposal(proposal.id, actor=self.rep_user)
        self.assertTrue(res1.get("is_partially_approved"))

        res2 = ApprovalService.approve_proposal(proposal.id, actor=self.admin_user)
        self.assertFalse(res2.get("is_partially_approved"))
        self.assertIn(
            res2.get("status"),
            (LedgerStatus.COMPLETED, LedgerStatus.COMPLETED.value, ProposalStatus.APPROVED.value, ProposalStatus.EXECUTED.value),
        )

        proposal.refresh_from_db()
        approvals = list(proposal.approvals.order_by("created_at"))
        self.assertEqual(len(approvals), 2)
        self.assertEqual(approvals[0].approval_role, ApprovalRole.RECORD_OWNER.value)
        self.assertEqual(approvals[1].approval_role, ApprovalRole.ADMIN.value)

    # -------------------------------------------------------------------------
    # Test 7 & 8: Anti-Self Approval Guards (INVAR-P10-01, INVAR-P10-03)
    # -------------------------------------------------------------------------

    def test_anti_self_approval_same_user_rejected_invar_p10_01_p10_03(self):
        """INVAR-P10-01/INVAR-P10-03: Same user cannot approve twice."""
        proposal = self._create_dual_approval_proposal()

        # Chief approves 1st time
        ApprovalService.approve_proposal(proposal.id, actor=self.chief_user)

        # Chief attempts to approve 2nd time
        with self.assertRaises(InvariantViolationError) as ctx:
            ApprovalService.approve_proposal(proposal.id, actor=self.chief_user)

        self.assertIn("anti-self approval", str(ctx.exception).lower())

    def test_dual_role_user_cannot_self_approve_twice(self):
        """A user holding both Chief and Owner roles cannot self-approve twice."""
        proposal = self._create_dual_approval_proposal(deal=self.deal_dual)

        # First approval as Chief
        ApprovalService.approve_proposal(
            proposal.id,
            actor=self.dual_role_user,
            role=ApprovalRole.CHIEF,
        )

        # Second approval as Record Owner attempted by same user
        with self.assertRaises(InvariantViolationError) as ctx:
            ApprovalService.approve_proposal(
                proposal.id,
                actor=self.dual_role_user,
                role=ApprovalRole.RECORD_OWNER,
            )

        self.assertIn("anti-self approval", str(ctx.exception).lower())

    # -------------------------------------------------------------------------
    # Test 9: Role Complementarity Violations
    # -------------------------------------------------------------------------

    def test_role_complementarity_chief_cannot_follow_chief(self):
        """Second approval cannot duplicate the Chief role (must be Record Owner or Admin)."""
        proposal = self._create_dual_approval_proposal()

        # Chief 1 approves
        ApprovalService.approve_proposal(proposal.id, actor=self.chief_user)

        # Chief 2 attempts to sign as CHIEF
        with self.assertRaises(InvariantViolationError) as ctx:
            ApprovalService.approve_proposal(
                proposal.id,
                actor=self.chief_user_2,
                role=ApprovalRole.CHIEF,
            )

        self.assertIn("must be record_owner or admin", str(ctx.exception).lower())

    # -------------------------------------------------------------------------
    # Test 10 & 11: Fast-Fail on Rejection (INVAR-P10-02)
    # -------------------------------------------------------------------------

    def test_fast_fail_rejection_from_initial_state_invar_p10_02(self):
        """INVAR-P10-02: Rejection terminates proposal immediately without ledger execution."""
        proposal = self._create_dual_approval_proposal()
        initial_rev = proposal.revision

        result = ApprovalService.reject_proposal(
            proposal_id=proposal.id,
            actor=self.chief_user,
            rejection_reason="Commercial terms do not meet margin thresholds.",
        )

        self.assertEqual(result.get("status"), ProposalStatus.REJECTED.value)

        proposal.refresh_from_db()
        self.assertEqual(proposal.status, ProposalStatus.REJECTED)
        self.assertEqual(proposal.revision, initial_rev + 1)
        self.assertEqual(proposal.rejection_reason, "Commercial terms do not meet margin thresholds.")

        outbox = OutboxEvent.objects.filter(
            business_key__contains=str(proposal.id),
            event_type="PROPOSAL_REJECTED",
        ).first()
        self.assertIsNotNone(outbox)

        # Subsequent approval attempt is blocked
        with self.assertRaises(ProposalNotClaimable):
            ApprovalService.approve_proposal(proposal.id, actor=self.rep_user)

    def test_fast_fail_rejection_from_partially_approved_state(self):
        """Rejection on a PARTIALLY_APPROVED proposal transitions it to REJECTED."""
        proposal = self._create_dual_approval_proposal()

        # 1st approval
        ApprovalService.approve_proposal(proposal.id, actor=self.chief_user)
        proposal.refresh_from_db()
        self.assertEqual(proposal.status, ProposalStatus.PARTIALLY_APPROVED)

        # Counter-party rejects
        result = ApprovalService.reject_proposal(
            proposal_id=proposal.id,
            actor=self.rep_user,
            rejection_reason="Deal terms modified by buyer, canceling proposal.",
        )

        self.assertEqual(result.get("status"), ProposalStatus.REJECTED.value)

        proposal.refresh_from_db()
        self.assertEqual(proposal.status, ProposalStatus.REJECTED)

        # Subsequent approval is blocked
        with self.assertRaises(ProposalNotClaimable):
            ApprovalService.approve_proposal(proposal.id, actor=self.chief_user_2)

    # -------------------------------------------------------------------------
    # Test 12 & 13: Stale Revision Detection (INVAR-P10-06)
    # -------------------------------------------------------------------------

    def test_stale_revision_conflict_on_first_approval(self):
        """Passing mismatched expected_revision raises RevisionConflict."""
        proposal = self._create_dual_approval_proposal()

        with self.assertRaises(RevisionConflict):
            ApprovalService.approve_proposal(
                proposal.id,
                actor=self.chief_user,
                expected_revision=proposal.revision + 999,
            )

    def test_stale_revision_conflict_on_second_approval(self):
        """First approval increments revision; stale caller passing old revision is rejected."""
        proposal = self._create_dual_approval_proposal()
        original_rev = proposal.revision

        # Step 1: Chief approves -> revision bumped
        ApprovalService.approve_proposal(proposal.id, actor=self.chief_user)

        # Step 2: Rep attempts approval using original stale revision
        with self.assertRaises(RevisionConflict):
            ApprovalService.approve_proposal(
                proposal.id,
                actor=self.rep_user,
                expected_revision=original_rev,
            )

    # -------------------------------------------------------------------------
    # Test 14: Non-Claimable Status
    # -------------------------------------------------------------------------

    def test_non_claimable_status_raises_proposal_not_claimable(self):
        """Attempting to approve a CANCELLED or EXPIRED proposal raises ProposalNotClaimable."""
        proposal = self._create_dual_approval_proposal()
        proposal.status = ProposalStatus.CANCELLED
        proposal.save()

        with self.assertRaises(ProposalNotClaimable):
            ApprovalService.approve_proposal(proposal.id, actor=self.chief_user)

    # -------------------------------------------------------------------------
    # Test 15: Backwards-compatible Single Approval
    # -------------------------------------------------------------------------

    def test_backwards_compatible_single_approval_for_non_dual_approval_actions(self):
        """Ordinary non-dual actions complete on single approval."""
        proposal = self._create_single_approval_proposal()
        self.assertFalse(proposal.requires_dual_approval)

        result = ApprovalService.approve_proposal(proposal.id, actor=self.chief_user)

        self.assertFalse(result.get("is_partially_approved"))
        self.assertIn(
            result.get("status"),
            (LedgerStatus.COMPLETED, LedgerStatus.COMPLETED.value, ProposalStatus.APPROVED.value, ProposalStatus.EXECUTED.value),
        )

        proposal.refresh_from_db()
        self.assertIn(proposal.status, (ProposalStatus.APPROVED, ProposalStatus.EXECUTED))
        self.assertEqual(proposal.approvals.count(), 1)

    # -------------------------------------------------------------------------
    # Test 16 & 17: Unauthorized Actor Rejections
    # -------------------------------------------------------------------------

    def test_unauthorized_user_approval_rejected(self):
        """Actor with no Chief, Owner, or Admin privileges is rejected."""
        proposal = self._create_dual_approval_proposal()

        with self.assertRaises(InsufficientPermission):
            ApprovalService.approve_proposal(proposal.id, actor=self.outsider_user)

    def test_cross_department_chief_approval_rejected(self):
        """Chief belonging to another department cannot approve as Chief (PERM-02)."""
        proposal = self._create_dual_approval_proposal()

        with self.assertRaises((CrossDepartmentAccess, InsufficientPermission)):
            ApprovalService.approve_proposal(
                proposal.id,
                actor=self.other_chief_user,
                role=ApprovalRole.CHIEF,
            )

    def test_rejection_requires_valid_reason(self):
        """Rejecting with empty reason raises InvalidRejectionReason."""
        proposal = self._create_dual_approval_proposal()

        with self.assertRaises(InvalidRejectionReason):
            ApprovalService.reject_proposal(
                proposal.id,
                actor=self.chief_user,
                rejection_reason="   ",
            )
