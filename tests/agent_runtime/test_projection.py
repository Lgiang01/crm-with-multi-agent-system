"""
Unit and Integration tests for GovernanceProjectionService and DiffService (WP1).
Enforces:
- ProjectedProposal dataclass / dict contracts
- Template protection: templates must not receive raw QuerySets
- Latest policy decision projection via order_by('-decided_at').first()
- Granular field diffs against ORM instances and new record creation
- ActorContext permission evaluation (claim, approve, reject, reconcile)
"""

import hashlib
import uuid
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.contrib.contenttypes.models import ContentType
from django.test import TestCase
from django.utils import timezone

from agent_runtime.models import (
    ActionProposal,
    AgentRelease,
    AgentRun,
    PolicyDecision,
    PolicyVerdict,
    ProposalStatus,
    RiskTier,
    RunStatus,
)
from agent_runtime.policy.actor_context import ActorContext
from agent_runtime.services.diff import DiffField, DiffService, ProposalDiff
from agent_runtime.services.projection import (
    GovernanceProjectionService,
    ProjectedProposal,
)
from agent_runtime.services.redaction import REDACTED_LABEL
from common.models import Department
from crm.models.lead import Lead

User = get_user_model()


class GovernanceProjectionServiceTestCase(TestCase):
    """Test suite for GovernanceProjectionService and DiffService."""

    def setUp(self):
        Group.objects.get_or_create(name='co-workers')
        # Create standard groups
        self.operators_group, _ = Group.objects.get_or_create(name="operators")
        self.chiefs_group, _ = Group.objects.get_or_create(name="chiefs")
        self.managers_group, _ = Group.objects.get_or_create(name="managers")
        self.superoperators_group, _ = Group.objects.get_or_create(name="superoperators")

        # Create departments
        self.dept_sales = Department.objects.create(name="Sales Department")
        self.dept_support = Department.objects.create(name="Support Department")

        # Users
        self.admin = User.objects.create_superuser(
            username="admin_proj",
            password="password123",
            email="admin@example.com"
        )
        self.admin_ctx = ActorContext.from_user(self.admin)

        self.sales_chief = User.objects.create_user(
            username="chief_sales",
            password="password123",
            email="chief_sales@example.com"
        )
        self.sales_chief.groups.add(self.chiefs_group, self.dept_sales)
        self.sales_chief_ctx = ActorContext.from_user(self.sales_chief)

        self.support_chief = User.objects.create_user(
            username="chief_support",
            password="password123",
            email="chief_support@example.com"
        )
        self.support_chief.groups.add(self.chiefs_group, self.dept_support)
        self.support_chief_ctx = ActorContext.from_user(self.support_chief)

        self.sales_manager = User.objects.create_user(
            username="manager_sales",
            password="password123",
            email="manager_sales@example.com"
        )
        self.sales_manager.groups.add(self.managers_group, self.dept_sales)
        self.sales_manager_ctx = ActorContext.from_user(self.sales_manager)

        self.sales_op = User.objects.create_user(
            username="op_sales",
            password="password123",
            email="op_sales@example.com"
        )
        self.sales_op.groups.add(self.operators_group, self.dept_sales)
        self.sales_op_ctx = ActorContext.from_user(self.sales_op)

        self.support_op = User.objects.create_user(
            username="op_support",
            password="password123",
            email="op_support@example.com"
        )
        self.support_op.groups.add(self.operators_group, self.dept_support)
        self.support_op_ctx = ActorContext.from_user(self.support_op)

        # Baseline release & run
        self.release = AgentRelease.objects.create(
            name="Projection Test Release",
            version="1.0.0",
            is_active=True
        )
        self.run = AgentRun.objects.create(
            actor=self.sales_op,
            department=self.dept_sales,
            release=self.release,
            idempotency_key_hash=hashlib.sha256(b"proj-key").hexdigest(),
            context_hash=hashlib.sha256(b"ctx").hexdigest(),
            status=RunStatus.PROPOSED,
        )

    def test_project_proposal_contract_and_dot_dict_access(self):
        """ProjectedProposal allows both dot access and dict access with correct types."""
        proposal = ActionProposal.objects.create(
            run=self.run,
            tool_call_id="call-dot-dict",
            action_key="crm.create_lead",
            risk_tier=RiskTier.LOW,
            sanitized_input={"name": "Nguyen Van A", "email": "a@test.com"},
            status=ProposalStatus.PROPOSED,
        )

        projected = GovernanceProjectionService.project_proposal(proposal, self.sales_op_ctx)

        # Check instance type
        self.assertIsInstance(projected, ProjectedProposal)

        # Dot access
        self.assertEqual(projected.action_key, "crm.create_lead")
        self.assertEqual(projected.status, ProposalStatus.PROPOSED)
        self.assertEqual(projected.risk_tier, RiskTier.LOW)

        # Dict access
        self.assertEqual(projected["action_key"], "crm.create_lead")
        self.assertEqual(projected["status"], ProposalStatus.PROPOSED)
        self.assertEqual(projected.get("risk_tier"), RiskTier.LOW)
        self.assertIn("action_key", projected)

        # to_dict conversion
        p_dict = projected.to_dict()
        self.assertIsInstance(p_dict, dict)
        self.assertEqual(p_dict["id"], str(proposal.id))
        self.assertEqual(p_dict["action_key"], "crm.create_lead")

    def test_templates_do_not_receive_raw_queryset(self):
        """project_queryset transforms QuerySet into list of ProjectedProposals."""
        for i in range(3):
            ActionProposal.objects.create(
                run=self.run,
                tool_call_id=f"call-qs-{i}",
                action_key="crm.create_lead",
                risk_tier=RiskTier.LOW,
                sanitized_input={"name": f"Lead {i}"},
                status=ProposalStatus.PROPOSED,
            )

        raw_qs = ActionProposal.objects.filter(run=self.run)
        projected_list = GovernanceProjectionService.project_queryset(raw_qs, self.sales_op_ctx)

        # Invariant: Must be a list, NOT a QuerySet
        self.assertIsInstance(projected_list, list)
        self.assertNotIsInstance(projected_list, ActionProposal.objects.none().__class__)
        self.assertEqual(len(projected_list), 3)
        for item in projected_list:
            self.assertIsInstance(item, ProjectedProposal)

    def test_policy_verdict_derived_from_latest_decision(self):
        """Policy verdict is taken from policy_decisions order_by('-decided_at').first()."""
        proposal = ActionProposal.objects.create(
            run=self.run,
            tool_call_id="call-policy-verdict",
            action_key="crm.convert_request",
            risk_tier=RiskTier.HIGH,
            status=ProposalStatus.PROPOSED,
        )

        # 1. No decision initially
        projected = GovernanceProjectionService.project_proposal(proposal, self.sales_op_ctx)
        self.assertIsNone(projected.policy_verdict)
        self.assertEqual(projected.policy_reason_code, "")

        # 2. First decision: BLOCKED
        d1 = PolicyDecision.objects.create(
            run=self.run,
            proposal=proposal,
            verdict=PolicyVerdict.BLOCKED,
            reason_code="MISSING_PERMISSION",
        )
        projected1 = GovernanceProjectionService.project_proposal(proposal, self.sales_op_ctx)
        self.assertEqual(projected1.policy_verdict, PolicyVerdict.BLOCKED)
        self.assertEqual(projected1.policy_reason_code, "MISSING_PERMISSION")

        # 3. Newer decision: REQUIRE_APPROVAL
        d2 = PolicyDecision.objects.create(
            run=self.run,
            proposal=proposal,
            verdict=PolicyVerdict.REQUIRE_APPROVAL,
            reason_code="HIGH_RISK_ACTION",
        )
        projected2 = GovernanceProjectionService.project_proposal(proposal, self.sales_op_ctx)
        # Invariant: Picks latest decision by decided_at
        self.assertEqual(projected2.policy_verdict, PolicyVerdict.REQUIRE_APPROVAL)
        self.assertEqual(projected2.policy_reason_code, "HIGH_RISK_ACTION")

    def test_diff_service_new_record_case(self):
        """When target record does not exist, marks is_new_record=True and diffs against None."""
        proposed_changes = {
            "first_name": "Tuan",
            "last_name": "Nguyen",
            "phone": "0912345678",
            "email": "tuan@example.com",
        }

        diff = DiffService.compute_diff(
            target_content_type="crm.lead",
            target_id=999999,  # Non-existent ID
            proposed_changes=proposed_changes,
            actor=self.admin_ctx,
        )

        self.assertTrue(diff.is_new_record)
        self.assertTrue(diff.has_changes)
        self.assertEqual(len(diff.fields), 4)

        for df in diff.fields:
            self.assertIsNone(df.current_value)
            self.assertTrue(df.is_changed)

    def test_diff_service_existing_record_case(self):
        """When target record exists, compares field-by-field against current ORM instance."""
        lead = Lead.objects.create(
            first_name="Van",
            last_name="Tran",
            phone="0901112233",
            email="van@example.com",
            description="Existing description",
        )

        lead_ct = ContentType.objects.get_for_model(Lead)
        proposed_changes = {
            "first_name": "Van",  # Unchanged
            "description": "Updated description via AI",  # Changed
        }

        diff = DiffService.compute_diff(
            target_content_type=lead_ct,
            target_id=lead.id,
            proposed_changes=proposed_changes,
            actor=self.admin_ctx,
        )

        self.assertFalse(diff.is_new_record)
        self.assertTrue(diff.has_changes)

        fields_by_name = {df.field_name: df for df in diff.fields}
        self.assertIn("first_name", fields_by_name)
        self.assertIn("description", fields_by_name)

        # first_name was not changed
        self.assertFalse(fields_by_name["first_name"].is_changed)
        self.assertEqual(fields_by_name["first_name"].current_value, "Van")
        self.assertEqual(fields_by_name["first_name"].proposed_value, "Van")

        # description was changed
        self.assertTrue(fields_by_name["description"].is_changed)
        self.assertEqual(fields_by_name["description"].current_value, "Existing description")
        self.assertEqual(fields_by_name["description"].proposed_value, "Updated description via AI")

    def test_diff_service_redaction_for_non_admin(self):
        """Sensitive fields and PII in diffs are redacted for non-administrators."""
        proposed_changes = {
            "password": "new_secret_password",
            "phone": "0987654321",
        }

        diff = DiffService.compute_diff(
            target_content_type=None,
            target_id=None,
            proposed_changes=proposed_changes,
            actor=self.sales_op_ctx,
        )

        fields_by_name = {df.field_name: df for df in diff.fields}
        self.assertTrue(fields_by_name["password"].is_sensitive)
        self.assertTrue(fields_by_name["password"].is_redacted)
        self.assertEqual(fields_by_name["password"].proposed_value, REDACTED_LABEL)

        # Phone string is masked via PII regex
        self.assertEqual(fields_by_name["phone"].proposed_value, REDACTED_LABEL)

    def test_permissions_can_claim(self):
        """Validates can_claim permission matrix."""
        # Proposal in PROPOSED status, unclaimed
        proposal = ActionProposal.objects.create(
            run=self.run,  # Belongs to Sales department
            tool_call_id="call-claim-test",
            action_key="crm.create_lead",
            risk_tier=RiskTier.LOW,
            status=ProposalStatus.PROPOSED,
        )

        # Sales operator can claim (same department)
        p_sales_op = GovernanceProjectionService.project_proposal(proposal, self.sales_op_ctx)
        self.assertTrue(p_sales_op.can_claim)

        # Support operator CANNOT claim (cross-department)
        p_support_op = GovernanceProjectionService.project_proposal(proposal, self.support_op_ctx)
        self.assertFalse(p_support_op.can_claim)

        # Superuser and Chief can claim
        self.assertTrue(GovernanceProjectionService.project_proposal(proposal, self.admin_ctx).can_claim)
        self.assertTrue(GovernanceProjectionService.project_proposal(proposal, self.sales_chief_ctx).can_claim)

        # Once claimed, nobody can claim
        proposal.claimed_by = self.sales_op
        proposal.claimed_at = timezone.now()
        proposal.save()

        p_claimed = GovernanceProjectionService.project_proposal(proposal, self.admin_ctx)
        self.assertFalse(p_claimed.can_claim)

    def test_permissions_can_approve_and_reject(self):
        """Validates Admin and same-department Chief approval permissions (INVAR-P05-02 / PERM-02)."""
        # High risk proposal in Sales
        high_risk_prop = ActionProposal.objects.create(
            run=self.run,
            tool_call_id="call-high-risk",
            action_key="crm.delete_deal",
            risk_tier=RiskTier.HIGH,
            status=ProposalStatus.PROPOSED,
        )

        # Operators and Managers cannot approve or reject
        p_op = GovernanceProjectionService.project_proposal(high_risk_prop, self.sales_op_ctx)
        self.assertFalse(p_op.can_approve)
        self.assertFalse(p_op.can_reject)

        p_mgr = GovernanceProjectionService.project_proposal(high_risk_prop, self.sales_manager_ctx)
        self.assertFalse(p_mgr.can_approve)
        self.assertFalse(p_mgr.can_reject)

        # Same-dept Chief and Superuser can approve and reject
        p_chief = GovernanceProjectionService.project_proposal(high_risk_prop, self.sales_chief_ctx)
        self.assertTrue(p_chief.can_approve)
        self.assertTrue(p_chief.can_reject)

        # Cross-dept Chief CANNOT approve or reject
        p_other_chief = GovernanceProjectionService.project_proposal(high_risk_prop, self.support_chief_ctx)
        self.assertFalse(p_other_chief.can_approve)
        self.assertFalse(p_other_chief.can_reject)

        p_admin = GovernanceProjectionService.project_proposal(high_risk_prop, self.admin_ctx)
        self.assertTrue(p_admin.can_approve)
        self.assertTrue(p_admin.can_reject)

        # Low risk proposal in Sales — still requires Chief or Admin for HITL approval
        low_risk_prop = ActionProposal.objects.create(
            run=self.run,
            tool_call_id="call-low-risk",
            action_key="crm.create_lead",
            risk_tier=RiskTier.LOW,
            status=ProposalStatus.PROPOSED,
        )

        p_low_chief = GovernanceProjectionService.project_proposal(low_risk_prop, self.sales_chief_ctx)
        self.assertTrue(p_low_chief.can_approve)
        self.assertTrue(p_low_chief.can_reject)

        p_low_op = GovernanceProjectionService.project_proposal(low_risk_prop, self.sales_op_ctx)
        self.assertFalse(p_low_op.can_approve)
        self.assertFalse(p_low_op.can_reject)

        p_other_op = GovernanceProjectionService.project_proposal(low_risk_prop, self.support_op_ctx)
        self.assertFalse(p_other_op.can_approve)
        self.assertFalse(p_other_op.can_reject)

    def test_permissions_claimed_by_another_user_prevents_approval(self):
        """When claimed by User A, User B (non-superuser) cannot approve it."""
        proposal = ActionProposal.objects.create(
            run=self.run,
            tool_call_id="call-claimed-approval",
            action_key="crm.create_lead",
            risk_tier=RiskTier.LOW,
            status=ProposalStatus.PROPOSED,
            claimed_by=self.sales_chief,
            claimed_at=timezone.now(),
        )

        # Claiming Chief can approve
        p_claimer = GovernanceProjectionService.project_proposal(proposal, self.sales_chief_ctx)
        self.assertTrue(p_claimer.can_approve)

        # Another non-superuser cannot approve if claimed by someone else
        p_mgr = GovernanceProjectionService.project_proposal(proposal, self.sales_manager_ctx)
        self.assertFalse(p_mgr.can_approve)

        # Admin superuser can always override and approve
        p_admin = GovernanceProjectionService.project_proposal(proposal, self.admin_ctx)
        self.assertTrue(p_admin.can_approve)

    def test_permissions_can_reconcile(self):
        """Only proposals/runs in NEEDS_ATTENTION can be reconciled by Admin or Manager."""
        normal_prop = ActionProposal.objects.create(
            run=self.run,
            tool_call_id="call-normal-recon",
            action_key="crm.create_lead",
            risk_tier=RiskTier.LOW,
            status=ProposalStatus.PROPOSED,
        )

        # In PROPOSED status -> can_reconcile is False
        self.assertFalse(GovernanceProjectionService.project_proposal(normal_prop, self.admin_ctx).can_reconcile)
        self.assertFalse(GovernanceProjectionService.project_proposal(normal_prop, self.sales_manager_ctx).can_reconcile)

        # Change run status to NEEDS_ATTENTION
        self.run.status = RunStatus.NEEDS_ATTENTION
        self.run.save()

        # Admin and Manager can reconcile
        self.assertTrue(GovernanceProjectionService.project_proposal(normal_prop, self.admin_ctx).can_reconcile)
        self.assertTrue(GovernanceProjectionService.project_proposal(normal_prop, self.sales_manager_ctx).can_reconcile)

        # Operator CANNOT reconcile even in NEEDS_ATTENTION
        self.assertFalse(GovernanceProjectionService.project_proposal(normal_prop, self.sales_op_ctx).can_reconcile)
