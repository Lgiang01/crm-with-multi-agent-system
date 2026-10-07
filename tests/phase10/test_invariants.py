"""Phase 10 Invariant Verification Test Suite.

Enforces and strictly proves all 6 core Phase 10 Invariants:
- INVAR-P10-01: Zero Domain Mutation on Deal Summary & Next-Step Drafts (Read-only guarantees).
- INVAR-P10-02: Server-Side Authoritative Stage Classification (Zero trust on client-side assertions).
- INVAR-P10-03: Dual-Approval Identity Separation & Anti-Self-Approval (Four-Eyes Principle / Maker-Checker).
- INVAR-P10-04: Payment Independence (DEAL-01 win_closing_date != payment received, DEAL-02 preserve 'r' and liquidate 'g/h/l').
- INVAR-P10-05: Pessimistic Row Locking & Stale Revision Guard (HTTP 409 / StaleRevisionError / RevisionConflict).
- INVAR-P10-06: Strict Ban on BOUNDED_AUTO for Terminal Proposals (Mandatory 100% HITL governance).
"""

from decimal import Decimal
import uuid

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group, Permission
from django.db import IntegrityError, transaction
from django.test import TestCase
from django.utils import timezone

from agent_runtime.ledger.exceptions import ConflictError

from agent_runtime.dto.deal_guidance_dtos import (
    DealCloseProposalDTO,
    DealStageProposalDTO,
    DealSummaryDTO,
    NextStepDraftDTO,
)
from agent_runtime.models import (
    ActionProposal,
    AgentRun,
    ApprovalRole,
    PolicyVerdict,
    ProposalApproval,
    ProposalStatus,
    RiskTier,
    StageClassification,
)
from agent_runtime.policy.actor_context import ActorContext
from agent_runtime.policy.engine import PolicyEvaluator
from agent_runtime.services.approval import ApprovalService
from agent_runtime.services.deal_guidance import (
    create_deal_close_proposal,
    create_deal_stage_proposal,
    create_next_step_draft,
    get_deal_summary,
)
from agent_runtime.services.deal_stage_classification import (
    classify_deal_stage,
    requires_dual_approval,
    validate_stage_transition,
)
from agent_runtime.services.exceptions import (
    InsufficientPermission,
    ProposalNotClaimable,
    RevisionConflict,
)
from common.models import Department
from crm.models import ClosingReason, Company, Contact, Currency, Deal, Payment, Stage
from crm.services.deals import close_deal, update_deal_stage
from crm.services.dto import (
    EntityNotFoundError,
    InvariantViolationError,
    PermissionDeniedError,
    StaleRevisionError,
    UpdateDealDTO,
    UpdateDealStageDTO,
    get_revision,
)

User = get_user_model()


class Phase10InvariantsTestSuite(TestCase):
    """Rigorous Invariant Verification for Phase 10 Governance and Deal Guidance."""

    def setUp(self):
        # 1. User Groups
        self.coworkers_group, _ = Group.objects.get_or_create(name="co-workers")
        self.chiefs_group, _ = Group.objects.get_or_create(name="chiefs")

        # 2. Departments
        self.dept_sales = Department.objects.create(name=f"Enterprise Sales {uuid.uuid4().hex[:6]}")
        self.dept_other = Department.objects.create(name=f"External Department {uuid.uuid4().hex[:6]}")

        # 3. Users
        # Sales Rep (Deal Owner)
        self.rep_user = User.objects.create_user(
            username=f"rep_{uuid.uuid4().hex[:8]}",
            email="rep@sales.local",
            password="password123",
            is_staff=True,
        )
        self.rep_user.groups.add(self.coworkers_group, self.dept_sales)

        # Department Chief (Approver 1)
        self.chief_user = User.objects.create_user(
            username=f"chief_{uuid.uuid4().hex[:8]}",
            email="chief@sales.local",
            password="password123",
            is_staff=True,
        )
        self.chief_user.groups.add(self.coworkers_group, self.chiefs_group, self.dept_sales)

        # Second Chief in Sales Department
        self.chief_user_2 = User.objects.create_user(
            username=f"chief2_{uuid.uuid4().hex[:8]}",
            email="chief2@sales.local",
            password="password123",
            is_staff=True,
        )
        self.chief_user_2.groups.add(self.coworkers_group, self.chiefs_group, self.dept_sales)

        # Dual-Role User (both Department Chief and Deal Owner)
        self.dual_role_user = User.objects.create_user(
            username=f"dual_{uuid.uuid4().hex[:8]}",
            email="dual@sales.local",
            password="password123",
            is_staff=True,
        )
        self.dual_role_user.groups.add(self.coworkers_group, self.chiefs_group, self.dept_sales)

        # Admin / Superuser
        self.admin_user = User.objects.create_superuser(
            username=f"admin_{uuid.uuid4().hex[:8]}",
            email="admin@sales.local",
            password="password123",
        )

        # Outsider user (from another department)
        self.outsider_user = User.objects.create_user(
            username=f"outsider_{uuid.uuid4().hex[:8]}",
            email="outsider@other.local",
            password="password123",
            is_staff=True,
        )
        self.outsider_user.groups.add(self.coworkers_group, self.dept_other)

        # Assign crm.change_deal model permissions
        deal_perm = Permission.objects.filter(codename="change_deal").first()
        if deal_perm:
            self.rep_user.user_permissions.add(deal_perm)
            self.chief_user.user_permissions.add(deal_perm)
            self.chief_user_2.user_permissions.add(deal_perm)
            self.dual_role_user.user_permissions.add(deal_perm)

        # 4. Currency
        self.currency = Currency.objects.create(
            name=f"USD_{uuid.uuid4().hex[:4]}",
            rate_to_state_currency=Decimal("1.0"),
            rate_to_marketing_currency=Decimal("1.0"),
            is_state_currency=True,
            is_marketing_currency=True,
        )

        # 5. CRM Pipeline Stages
        self.stage_discovery = Stage.objects.create(
            name="Discovery",
            department=self.dept_sales,
            index_number=10,
            success_stage=False,
            conditional_success_stage=False,
        )
        self.stage_proposal = Stage.objects.create(
            name="Proposal Review",
            department=self.dept_sales,
            index_number=20,
            success_stage=False,
            conditional_success_stage=False,
        )
        self.stage_won = Stage.objects.create(
            name="Closed Won Direct",
            department=self.dept_sales,
            index_number=90,
            success_stage=True,
            conditional_success_stage=False,
        )
        self.stage_conditional = Stage.objects.create(
            name="Closed Won Escrow",
            department=self.dept_sales,
            index_number=80,
            success_stage=False,
            conditional_success_stage=True,
        )
        self.stage_external = Stage.objects.create(
            name="External Marketing Stage",
            department=self.dept_other,
            index_number=10,
            success_stage=False,
            conditional_success_stage=False,
        )

        # 6. Closing Reasons
        self.close_reason_won = ClosingReason.objects.create(
            name="Customer Signed Agreement",
            department=self.dept_sales,
            success_reason=True,
            index_number=1,
        )
        self.close_reason_lost = ClosingReason.objects.create(
            name="Customer Lost to Competitor",
            department=self.dept_sales,
            success_reason=False,
            index_number=2,
        )

        # 7. Counterparties & Deal
        self.company = Company.objects.create(
            full_name=f"Acme Enterprise {uuid.uuid4().hex[:6]}",
            owner=self.rep_user,
            department=self.dept_sales,
        )
        self.contact = Contact.objects.create(
            first_name="Jane",
            last_name="Doe",
            email="jane.doe@acme.corp",
            company=self.company,
            owner=self.rep_user,
            department=self.dept_sales,
        )
        self.deal = Deal.objects.create(
            name="Acme Cloud Platform License",
            owner=self.rep_user,
            company=self.company,
            contact=self.contact,
            department=self.dept_sales,
            stage=self.stage_discovery,
            amount=Decimal("150000.00"),
            currency=self.currency,
            active=True,
            workflow="2026-10-01: Deal created by rep",
            ticket="TKT-ACME-001",
            next_step="Initial Architecture Review",
            next_step_date=timezone.now().date(),
        )

        # 8. Seed Payments on Deal
        self.payment_received = Payment.objects.create(
            deal=self.deal,
            amount=Decimal("30000.00"),
            status=Payment.RECEIVED,
            currency=self.currency,
        )
        self.payment_guaranteed = Payment.objects.create(
            deal=self.deal,
            amount=Decimal("60000.00"),
            status=Payment.GUARANTEED,
            currency=self.currency,
        )
        self.payment_scheduled = Payment.objects.create(
            deal=self.deal,
            amount=Decimal("60000.00"),
            status=Payment.HIGH_PROBABILITY,
            currency=self.currency,
        )

    # --------------------------------------------------------------------------
    # INVAR-P10-01: Zero Domain Mutation on Brief & Next-Step Drafts
    # --------------------------------------------------------------------------
    def test_invar_p10_01_deal_summary_zero_db_mutation(self):
        """INVAR-P10-01: get_deal_summary is strictly read-only and causes zero DB mutations."""
        pre_deal_rev = get_revision(self.deal)
        pre_deal_updated = self.deal.update_date
        pre_payments_count = Payment.objects.filter(deal=self.deal).count()

        summary = get_deal_summary(self.deal.id, self.rep_user)

        self.assertIsInstance(summary, DealSummaryDTO)
        self.assertEqual(summary.deal_id, self.deal.id)
        self.assertEqual(summary.received_payments_count, 1)
        self.assertEqual(summary.scheduled_payments_count, 2)

        # Database state verification
        self.deal.refresh_from_db()
        self.assertEqual(get_revision(self.deal), pre_deal_rev)
        self.assertEqual(self.deal.update_date, pre_deal_updated)
        self.assertEqual(Payment.objects.filter(deal=self.deal).count(), pre_payments_count)

    def test_invar_p10_01_next_step_draft_zero_db_mutation_and_mandatory_draft_flags(self):
        """INVAR-P10-01: create_next_step_draft enforces is_draft=True and does not mutate deal.next_step."""
        initial_next_step = self.deal.next_step
        initial_rev = get_revision(self.deal)

        draft_data = {
            "recommended_next_step": "Present security whitepaper to VP of Infrastructure",
            "recommended_step_date": timezone.now().date(),
            "rationale": "High stakeholder interest in SOC2 compliance.",
            "confidence": 0.94,
            "citations": ["doc:soc2_audit.pdf"],
            "key_assumptions": ["Customer operates in AWS us-east-1"],
        }

        draft = create_next_step_draft(self.deal.id, self.rep_user, draft_data)

        self.assertIsInstance(draft, NextStepDraftDTO)
        self.assertTrue(draft.is_draft)
        self.assertTrue(draft.human_verification_required)
        self.assertEqual(draft.recommended_step, "Present security whitepaper to VP of Infrastructure")

        # Prove zero mutation on the Deal model in the database
        self.deal.refresh_from_db()
        self.assertEqual(self.deal.next_step, initial_next_step)
        self.assertEqual(get_revision(self.deal), initial_rev)

    def test_invar_p10_01_dtos_are_strictly_immutable_frozen(self):
        """INVAR-P10-01: DTOs are frozen=True and forbid unexpected mutations/extra fields."""
        summary = get_deal_summary(self.deal.id, self.rep_user)
        with self.assertRaises(Exception):
            summary.amount = 999999.0  # Cannot modify frozen Pydantic model

        draft = create_next_step_draft(
            self.deal.id,
            self.rep_user,
            {"recommended_next_step": "Follow up", "rationale": "Valid rationale"},
        )
        with self.assertRaises(Exception):
            draft.is_draft = False  # Cannot modify frozen Pydantic model

    # --------------------------------------------------------------------------
    # INVAR-P10-02: Server-Side Authoritative Stage Classification
    # --------------------------------------------------------------------------
    def test_invar_p10_02_server_rejects_client_asserted_classification(self):
        """INVAR-P10-02: Server determines classification directly from DB flags; client claim is ignored."""
        # 1. Target stage in DB is success_stage=True.
        # Client maliciously/erroneously asserts ORDINARY to bypass dual approval.
        proposal = create_deal_stage_proposal(
            deal_id=self.deal.id,
            target_stage_id=self.stage_won.id,
            actor=self.rep_user,
            reason="Won competitive tender",
            client_context={"proposed_classification": "ORDINARY"},
        )
        # Server must override and enforce SUCCESS_STAGE and requires_dual_approval=True
        self.assertEqual(
            proposal.sanitized_input["classification"],
            StageClassification.SUCCESS_STAGE.value,
        )
        self.assertTrue(proposal.requires_dual_approval)
        self.assertEqual(proposal.risk_tier, RiskTier.CRITICAL)

        # 2. Target stage in DB is ORDINARY.
        # Client asserts SUCCESS_STAGE.
        proposal_ord = create_deal_stage_proposal(
            deal_id=self.deal.id,
            target_stage_id=self.stage_proposal.id,
            actor=self.rep_user,
            reason="Advancing pipeline",
            client_context={"proposed_classification": "SUCCESS_STAGE"},
        )
        # Server enforces ORDINARY and requires_dual_approval=False
        self.assertEqual(
            proposal_ord.sanitized_input["classification"],
            StageClassification.ORDINARY.value,
        )
        self.assertFalse(proposal_ord.requires_dual_approval)
        self.assertEqual(proposal_ord.risk_tier, RiskTier.HIGH)

    def test_invar_p10_02_department_boundary_enforcement_deal_04(self):
        """INVAR-P10-02 / DEAL-04: Cannot transition Deal to a Stage belonging to another department."""
        with self.assertRaises(InvariantViolationError) as ctx:
            validate_stage_transition(self.deal, self.stage_external, actor=self.rep_user)
        self.assertIn("DEAL-04", str(ctx.exception))

    def test_invar_p10_02_conditional_success_equivalence(self):
        """INVAR-P10-02 / INVAR-P10-04: CONDITIONAL_SUCCESS_STAGE requires dual approval and CRITICAL tier."""
        cls_val = classify_deal_stage(self.stage_conditional)
        self.assertEqual(cls_val, StageClassification.CONDITIONAL_SUCCESS_STAGE)
        self.assertTrue(requires_dual_approval(cls_val))

        proposal = create_deal_stage_proposal(
            deal_id=self.deal.id,
            target_stage_id=self.stage_conditional.id,
            actor=self.rep_user,
            reason="Escrow agreement executed",
        )
        self.assertTrue(proposal.requires_dual_approval)
        self.assertEqual(proposal.risk_tier, RiskTier.CRITICAL)
        self.assertEqual(
            proposal.sanitized_input["classification"],
            StageClassification.CONDITIONAL_SUCCESS_STAGE.value,
        )

    # --------------------------------------------------------------------------
    # INVAR-P10-03: Dual-Approval Identity Separation & Anti-Self-Approval
    # --------------------------------------------------------------------------
    def test_invar_p10_03_anti_self_approval_guard(self):
        """INVAR-P10-03: A dual-role user (both Chief and Owner) cannot sign both approval roles."""
        # Create a deal owned by dual_role_user
        deal_dual = Deal.objects.create(
            name="Dual Owner Deal",
            owner=self.dual_role_user,
            company=self.company,
            department=self.dept_sales,
            stage=self.stage_discovery,
            currency=self.currency,
            next_step="Initial Review",
            next_step_date=timezone.now().date(),
        )
        proposal = create_deal_stage_proposal(
            deal_id=deal_dual.id,
            target_stage_id=self.stage_won.id,
            actor=self.dual_role_user,
            reason="Won deal",
        )
        self.assertTrue(proposal.requires_dual_approval)

        # Step 1: dual_role_user approves as RECORD_OWNER
        res1 = ApprovalService.approve_proposal(
            proposal_id=proposal.id,
            actor=self.dual_role_user,
            role=ApprovalRole.RECORD_OWNER,
            note="Owner signature",
        )
        self.assertEqual(res1["status"], ProposalStatus.PARTIALLY_APPROVED.value)

        # Step 2: dual_role_user attempts to approve as CHIEF on the same proposal
        with self.assertRaises((InvariantViolationError, InsufficientPermission)) as ctx:
            ApprovalService.approve_proposal(
                proposal_id=proposal.id,
                actor=self.dual_role_user,
                role=ApprovalRole.CHIEF,
                note="Attempting to self-approve as Chief",
            )
        self.assertIn("INVAR-P10", str(ctx.exception))

    def test_invar_p10_03_db_unique_constraints_enforce_identity_separation(self):
        """INVAR-P10-03: Database constraints strictly enforce unique approver per proposal."""
        proposal = create_deal_stage_proposal(
            deal_id=self.deal.id,
            target_stage_id=self.stage_won.id,
            actor=self.rep_user,
            reason="Won",
        )

        # Create signature 1
        ProposalApproval.objects.create(
            proposal=proposal,
            approver=self.chief_user,
            approval_role=ApprovalRole.CHIEF,
            decision="APPROVED",
        )

        # Attempt to insert signature 2 by the SAME user on the SAME proposal
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                ProposalApproval.objects.create(
                    proposal=proposal,
                    approver=self.chief_user,
                    approval_role=ApprovalRole.RECORD_OWNER,
                    decision="APPROVED",
                )

    def test_invar_p10_03_fast_fail_on_rejection(self):
        """INVAR-P10-03: Fast-fail: Rejection by either party immediately terminates proposal to REJECTED."""
        proposal = create_deal_stage_proposal(
            deal_id=self.deal.id,
            target_stage_id=self.stage_won.id,
            actor=self.rep_user,
            reason="Won",
        )

        # Step 1: Chief approves
        ApprovalService.approve_proposal(
            proposal_id=proposal.id,
            actor=self.chief_user,
            role=ApprovalRole.CHIEF,
            note="Chief approved",
        )
        proposal.refresh_from_db()
        self.assertEqual(proposal.status, ProposalStatus.PARTIALLY_APPROVED)

        # Step 2: Owner rejects
        res_reject = ApprovalService.reject_proposal(
            proposal_id=proposal.id,
            actor=self.rep_user,
            rejection_reason="Legal dispute in indemnity clause",
            role=ApprovalRole.RECORD_OWNER,
        )
        self.assertEqual(res_reject["status"], ProposalStatus.REJECTED.value)

        # Verify proposal state
        proposal.refresh_from_db()
        self.assertEqual(proposal.status, ProposalStatus.REJECTED)
        self.assertEqual(proposal.rejection_reason, "Legal dispute in indemnity clause")

        # Step 3: Subsequent attempts to approve must be blocked
        with self.assertRaises(ProposalNotClaimable):
            ApprovalService.approve_proposal(
                proposal_id=proposal.id,
                actor=self.admin_user,
                role=ApprovalRole.ADMIN,
            )

    # --------------------------------------------------------------------------
    # INVAR-P10-04: Payment Independence (DEAL-01 & DEAL-02)
    # --------------------------------------------------------------------------
    def test_invar_p10_04_deal_01_win_closing_never_auto_creates_payment(self):
        """INVAR-P10-04 / DEAL-01: Won closing transitions stage and sets win_closing_date without auto-creating Payment."""
        initial_payments_count = Payment.objects.filter(deal=self.deal).count()
        actor_ctx = ActorContext.from_user(self.rep_user)

        dto = UpdateDealDTO(
            deal_id=self.deal.id,
            expected_revision=get_revision(self.deal),
            closing_reason_id=self.close_reason_won.id,
        )

        res = close_deal(actor_ctx, dto)
        self.assertTrue(res.success)

        self.deal.refresh_from_db()
        self.assertFalse(self.deal.active)
        self.assertIsNotNone(self.deal.win_closing_date)
        self.assertIsNotNone(self.deal.closing_date)
        self.assertEqual(self.deal.stage_id, self.stage_won.id)

        # DEAL-01 Strict Proof: Zero new payments created!
        final_payments_count = Payment.objects.filter(deal=self.deal).count()
        self.assertEqual(
            initial_payments_count,
            final_payments_count,
            "DEAL-01 Invariant violated: Auto-created Payment during Won closing!",
        )

    def test_invar_p10_04_deal_02_lost_closing_preserves_received_liquidates_scheduled(self):
        """INVAR-P10-04 / DEAL-02: Lost closing preserves all status='r' payments and deletes 'g','h','l' payments."""
        self.assertEqual(Payment.objects.filter(deal=self.deal, status=Payment.RECEIVED).count(), 1)
        self.assertEqual(
            Payment.objects.filter(
                deal=self.deal,
                status__in=[Payment.GUARANTEED, Payment.HIGH_PROBABILITY, Payment.LOW_PROBABILITY],
            ).count(),
            2,
        )

        actor_ctx = ActorContext.from_user(self.rep_user)
        dto = UpdateDealDTO(
            deal_id=self.deal.id,
            expected_revision=get_revision(self.deal),
            closing_reason_id=self.close_reason_lost.id,
        )

        res = close_deal(actor_ctx, dto)
        self.assertTrue(res.success)

        self.deal.refresh_from_db()
        self.assertFalse(self.deal.active)
        self.assertIsNone(self.deal.win_closing_date)
        self.assertIsNotNone(self.deal.closing_date)

        # DEAL-02 Strict Proof:
        # 1. status='r' (RECEIVED) must be preserved!
        received_remaining = Payment.objects.filter(deal=self.deal, status=Payment.RECEIVED)
        self.assertEqual(received_remaining.count(), 1)
        self.assertEqual(received_remaining.first().id, self.payment_received.id)

        # 2. Scheduled/pending payments ('g','h','l') must be liquidated/purged!
        scheduled_remaining = Payment.objects.filter(
            deal=self.deal,
            status__in=[Payment.GUARANTEED, Payment.HIGH_PROBABILITY, Payment.LOW_PROBABILITY],
        )
        self.assertEqual(
            scheduled_remaining.count(),
            0,
            "DEAL-02 Invariant violated: Unreceived payments were not liquidated upon Lost closing!",
        )

    def test_invar_p10_04_stage_transition_to_success_never_creates_or_marks_received(self):
        """INVAR-P10-04 / DEAL-01: update_deal_stage into success stage never generates Payment or marks received."""
        initial_payments_count = Payment.objects.filter(deal=self.deal).count()
        actor_ctx = ActorContext.from_user(self.rep_user)

        dto = UpdateDealStageDTO(
            deal_id=self.deal.id,
            target_stage_id=self.stage_won.id,
            expected_revision=get_revision(self.deal),
        )

        res = update_deal_stage(actor_ctx, dto)
        self.assertTrue(res.success)

        self.deal.refresh_from_db()
        self.assertEqual(self.deal.stage_id, self.stage_won.id)
        self.assertIsNotNone(self.deal.win_closing_date)

        # Strict Proof: Payment count unchanged
        self.assertEqual(
            Payment.objects.filter(deal=self.deal).count(),
            initial_payments_count,
        )

    # --------------------------------------------------------------------------
    # INVAR-P10-05: Pessimistic Row Locking & Stale Revision Guard
    # --------------------------------------------------------------------------
    def test_invar_p10_05_stale_revision_rejected_on_stage_proposal(self):
        """INVAR-P10-05: create_deal_stage_proposal raises StaleRevisionError when expected_revision mismatches."""
        stale_client_context = {"expected_revision": "invalid_outdated_revision_hash"}

        with self.assertRaises(StaleRevisionError) as ctx:
            create_deal_stage_proposal(
                deal_id=self.deal.id,
                target_stage_id=self.stage_proposal.id,
                actor=self.rep_user,
                reason="Advancing stage",
                client_context=stale_client_context,
            )
        self.assertIn("Stale revision", str(ctx.exception))

    def test_invar_p10_05_stale_revision_rejected_on_close_proposal(self):
        """INVAR-P10-05: create_deal_close_proposal raises StaleRevisionError when expected_revision mismatches."""
        stale_client_context = {"expected_revision": "stale_hash_12345"}

        with self.assertRaises(StaleRevisionError) as ctx:
            create_deal_close_proposal(
                deal_id=self.deal.id,
                success_reason=True,
                close_reason_id=self.close_reason_won.id,
                actor=self.rep_user,
                reason="Won",
                client_context=stale_client_context,
            )
        self.assertIn("Stale revision", str(ctx.exception))

    def test_invar_p10_05_stale_revision_guard_on_approval_execution(self):
        """INVAR-P10-05: ApprovalService detects modified target Deal and raises RevisionConflict."""
        proposal = create_deal_stage_proposal(
            deal_id=self.deal.id,
            target_stage_id=self.stage_proposal.id,
            actor=self.rep_user,
            reason="Advancing pipeline",
        )
        self.assertEqual(proposal.risk_tier, RiskTier.HIGH)

        # Concurrent modification: Deal amount changes, updating its revision
        self.deal.amount = Decimal("200000.00")
        self.deal.save()

        # Rep attempts to approve proposal against stale revision
        with self.assertRaises((ConflictError, RevisionConflict, StaleRevisionError)) as ctx:
            ApprovalService.approve_proposal(
                proposal_id=proposal.id,
                actor=self.chief_user,
                role=ApprovalRole.CHIEF,
            )
        self.assertTrue(
            "Target Deal" in str(ctx.exception)
            or "Stale revision" in str(ctx.exception)
            or "conflict" in str(ctx.exception).lower()
        )

    # --------------------------------------------------------------------------
    # INVAR-P10-06: Strict Ban on BOUNDED_AUTO for Terminal Proposals
    # --------------------------------------------------------------------------
    def test_invar_p10_06_policy_engine_strictly_bans_bounded_auto_for_deal_close(self):
        """INVAR-P10-06: PolicyEvaluator mandates 100% HITL approval for CRM_CLOSE_DEAL (never ALLOW_BOUNDED)."""
        run = AgentRun.objects.create(
            actor=self.rep_user,
            department_id=self.dept_sales.id,
            idempotency_key_hash=uuid.uuid4().hex,
        )
        payload = {
            "deal_id": self.deal.id,
            "closing_reason_id": self.close_reason_won.id,
            "is_success_close": True,
            "requires_dual_approval": True,
        }

        decision = PolicyEvaluator.evaluate(
            run=run,
            actor=self.rep_user,
            action_key="CRM_CLOSE_DEAL",
            target=self.deal,
            payload=payload,
            expected_revision=get_revision(self.deal),
            evidence_ids=["evidence:docusign_contract_signed"],
            persist_decision=True,
        )

        self.assertEqual(decision.verdict, PolicyVerdict.REQUIRE_APPROVAL)
        self.assertEqual(decision.reason_code, "TERMINAL_DEAL_REQUIRES_HUMAN_APPROVAL")
        self.assertEqual(decision.violation_details["risk_tier"], RiskTier.CRITICAL)
        self.assertEqual(decision.violation_details["execution_mode"], "HITL_APPROVAL")
        self.assertTrue(decision.violation_details["requires_human_approval"])
        self.assertTrue(decision.violation_details["requires_dual_approval"])
        self.assertNotEqual(decision.verdict, PolicyVerdict.ALLOW_BOUNDED)

    def test_invar_p10_06_policy_engine_strictly_bans_bounded_auto_for_success_stage(self):
        """INVAR-P10-06: PolicyEvaluator mandates 100% HITL for transitions into SUCCESS_STAGE."""
        run = AgentRun.objects.create(
            actor=self.rep_user,
            department_id=self.dept_sales.id,
            idempotency_key_hash=uuid.uuid4().hex,
        )
        payload = {
            "deal_id": self.deal.id,
            "target_stage_id": self.stage_won.id,
            "requires_dual_approval": True,
        }

        decision = PolicyEvaluator.evaluate(
            run=run,
            actor=self.rep_user,
            action_key="CRM_UPDATE_DEAL_STAGE",
            target=self.deal,
            payload=payload,
            expected_revision=get_revision(self.deal),
            evidence_ids=["evidence:docusign_contract_signed"],
            persist_decision=True,
        )

        self.assertEqual(decision.verdict, PolicyVerdict.REQUIRE_APPROVAL)
        self.assertEqual(decision.reason_code, "TERMINAL_DEAL_REQUIRES_HUMAN_APPROVAL")
        self.assertEqual(decision.violation_details["risk_tier"], RiskTier.CRITICAL)
        self.assertNotEqual(decision.verdict, PolicyVerdict.ALLOW_BOUNDED)

    def test_invar_p10_06_policy_engine_strictly_bans_bounded_auto_for_conditional_success_stage(self):
        """INVAR-P10-06: PolicyEvaluator mandates 100% HITL for transitions into CONDITIONAL_SUCCESS_STAGE."""
        run = AgentRun.objects.create(
            actor=self.rep_user,
            department_id=self.dept_sales.id,
            idempotency_key_hash=uuid.uuid4().hex,
        )
        # Even if payload omits requires_dual_approval=True, PolicyEvaluator queries DB stage authoritative flags
        payload = {
            "deal_id": self.deal.id,
            "target_stage_id": self.stage_conditional.id,
        }

        decision = PolicyEvaluator.evaluate(
            run=run,
            actor=self.rep_user,
            action_key="CRM_UPDATE_DEAL_STAGE",
            target=self.deal,
            payload=payload,
            expected_revision=get_revision(self.deal),
            evidence_ids=["evidence:docusign_contract_signed"],
            persist_decision=True,
        )

        self.assertEqual(decision.verdict, PolicyVerdict.REQUIRE_APPROVAL)
        self.assertEqual(decision.reason_code, "TERMINAL_DEAL_REQUIRES_HUMAN_APPROVAL")
        self.assertEqual(decision.violation_details["risk_tier"], RiskTier.CRITICAL)
        self.assertNotEqual(decision.verdict, PolicyVerdict.ALLOW_BOUNDED)
