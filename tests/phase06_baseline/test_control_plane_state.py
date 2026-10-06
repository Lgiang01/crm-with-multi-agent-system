"""
tests/phase06_baseline/test_control_plane_state.py

Phase 06 Baseline Snapshot: Control Plane Models, FSM State Machine, Services, and Kill Switch.
Captures verbatim Phase 05 behavior before Phase 06 Workspace & BFF changes.
"""

import hashlib
import json
import uuid
from datetime import date
from unittest.mock import MagicMock, patch

from django.apps import apps
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.test import RequestFactory, TestCase, override_settings

from agent_runtime.kill_switch import (
    FEATURE_FLAG_GOVERNANCE_COCKPIT,
    is_control_plane_enabled,
    is_governance_cockpit_enabled,
    require_control_plane,
    require_governance_cockpit,
)
from agent_runtime.models import (
    ActionProposal,
    AgentRelease,
    AgentRun,
    HandoffCase,
    KnowledgeActivePointer,
    KnowledgeIndexRun,
    LedgerStatus,
    OutboxEvent,
    OutboxStatus,
    PolicyDecision,
    PolicyVerdict,
    ProposalStatus,
    RiskTier,
    RunStatus,
    ToolInvocation,
)
from agent_runtime.policy.actor_context import ActorContext
from agent_runtime.services.approval import ApprovalService
from agent_runtime.services.projection import GovernanceProjectionService
from agent_runtime.services.redaction import REDACTED_LABEL, RedactionService
from agent_runtime.services.rejection import RejectionService
from agent_runtime.services.release_control import ReleaseControlService
from common.models import Department
from crm.models import Deal, Stage

User = get_user_model()


class TestPhase05ControlPlaneStateBaseline(TestCase):
    """
    Verifies agent_runtime 9 models, FSM state choices, service contracts, and kill-switch mechanisms.
    """

    def setUp(self):
        self.factory = RequestFactory()

        # Groups - co-workers first to satisfy user_creation_handler
        self.group_coworkers, _ = Group.objects.get_or_create(name='co-workers')
        self.group_chiefs, _ = Group.objects.get_or_create(name='chiefs')
        self.group_managers, _ = Group.objects.get_or_create(name='managers')
        self.group_operators, _ = Group.objects.get_or_create(name='operators')
        self.group_superoperators, _ = Group.objects.get_or_create(name='superoperators')

        # Department
        self.dept_sales = Department.objects.create(name="Sales Dept Control Plane P06")

        # Users
        self.admin_user = User.objects.create_superuser(
            username="p06_cp_admin", password="password123", email="admin@example.com"
        )
        self.chief_user = User.objects.create_user(
            username="p06_cp_chief", password="password123", email="chief@example.com"
        )
        self.chief_user.groups.add(self.group_chiefs, self.dept_sales)
        self.chief_user.is_chief = True

        self.operator_user = User.objects.create_user(
            username="p06_cp_op", password="password123", email="op@example.com"
        )
        self.operator_user.groups.add(self.group_operators, self.dept_sales)
        self.operator_user.is_operator = True

        # CRM Objects for target mutations
        self.stage = Stage.objects.create(name="Stage Discovery CP", department=self.dept_sales, index_number=1)
        self.stage_next = Stage.objects.create(name="Stage Negotiation CP", department=self.dept_sales, index_number=2)
        self.deal = Deal.objects.create(
            name="CP Target Deal",
            ticket="tk_cp_01",
            stage=self.stage,
            department=self.dept_sales,
            owner=self.operator_user,
            next_step="Initial Discovery",
            next_step_date=date(2026, 10, 20),
            amount=10000000,
        )

        # Baseline Agent Release
        self.release = AgentRelease.objects.create(
            name="Release 1.0.0",
            version="1.0.0",
            prompt_hash=hashlib.sha256(b"v1_prompt").hexdigest(),
            provider_hash=hashlib.sha256(b"v1_provider").hexdigest(),
            tool_hash=hashlib.sha256(b"v1_tool").hexdigest(),
            policy_hash=hashlib.sha256(b"v1_policy").hexdigest(),
            is_active=True,
        )

    def test_model_registry_and_tables(self):
        """Verifies exactly 9 agent_runtime models are registered and mapped to database."""
        app_config = apps.get_app_config('agent_runtime')
        model_names = set(app_config.models.keys())
        expected_models = {
            'actionproposal',
            'agentrelease',
            'agentrun',
            'handoffcase',
            'knowledgeactivepointer',
            'knowledgeindexrun',
            'outboxevent',
            'policydecision',
            'toolinvocation',
        }
        self.assertEqual(model_names, expected_models)

    def test_fsm_statuses_and_verdicts_enums(self):
        """Verifies Phase 05 FSM states for Run, Proposal, RiskTier, and PolicyVerdict."""
        # 11 RunStatus choices
        self.assertEqual(len(RunStatus.choices), 11)
        self.assertIn(RunStatus.RECEIVED, RunStatus.values)
        self.assertIn(RunStatus.WAITING_HUMAN, RunStatus.values)
        self.assertIn(RunStatus.COMPLETED, RunStatus.values)
        self.assertIn(RunStatus.BLOCKED, RunStatus.values)

        # 6 ProposalStatus choices
        self.assertEqual(len(ProposalStatus.choices), 6)
        self.assertIn(ProposalStatus.PROPOSED, ProposalStatus.values)
        self.assertIn(ProposalStatus.APPROVED, ProposalStatus.values)
        self.assertIn(ProposalStatus.REJECTED, ProposalStatus.values)
        self.assertIn(ProposalStatus.EXECUTED, ProposalStatus.values)

        # 4 RiskTier choices
        self.assertEqual(len(RiskTier.choices), 4)
        self.assertIn(RiskTier.LOW, RiskTier.values)
        self.assertIn(RiskTier.MEDIUM, RiskTier.values)
        self.assertIn(RiskTier.HIGH, RiskTier.values)
        self.assertIn(RiskTier.CRITICAL, RiskTier.values)

        # 4 PolicyVerdict choices
        self.assertEqual(len(PolicyVerdict.choices), 4)
        self.assertIn(PolicyVerdict.ALLOW_BOUNDED, PolicyVerdict.values)
        self.assertIn(PolicyVerdict.REQUIRE_APPROVAL, PolicyVerdict.values)
        self.assertIn(PolicyVerdict.BLOCKED, PolicyVerdict.values)
        self.assertIn(PolicyVerdict.NEEDS_ATTENTION, PolicyVerdict.values)

    def test_kill_switch_control_plane_and_governance(self):
        """Verifies global CONTROL_PLANE_ENABLED and FEATURE_FLAG_GOVERNANCE_COCKPIT toggles."""
        # Normal state
        self.assertTrue(is_control_plane_enabled())
        self.assertTrue(is_governance_cockpit_enabled())

        # Test require_control_plane decorator
        @require_control_plane
        def sample_cp_view(request):
            from django.http import JsonResponse
            return JsonResponse({'status': 'ok'})

        # Test require_governance_cockpit decorator
        @require_governance_cockpit
        def sample_gov_view(request):
            from django.http import JsonResponse
            return JsonResponse({'status': 'ok'})

        request = self.factory.get('/api/test')

        with override_settings(CONTROL_PLANE_ENABLED=False):
            self.assertFalse(is_control_plane_enabled())
            resp_cp = sample_cp_view(request)
            self.assertEqual(resp_cp.status_code, 503)
            data_cp = json.loads(resp_cp.content)
            self.assertEqual(data_cp['error']['code'], 'SERVICE_UNAVAILABLE')

        with override_settings(FEATURE_FLAG_GOVERNANCE_COCKPIT=False):
            self.assertFalse(is_governance_cockpit_enabled())
            resp_gov = sample_gov_view(request)
            self.assertEqual(resp_gov.status_code, 503)
            data_gov = json.loads(resp_gov.content)
            self.assertEqual(data_gov['error']['code'], 'KILL_SWITCH_ACTIVE')

    def test_rejection_service_zero_mutation(self):
        """RejectionService sets proposal to REJECTED with zero mutation on target CRM object."""
        run = AgentRun.objects.create(
            actor=self.operator_user,
            department=self.dept_sales,
            release=self.release,
            source_channel="test",
            idempotency_key_hash=hashlib.sha256(uuid.uuid4().bytes).hexdigest(),
            status=RunStatus.WAITING_HUMAN,
        )
        proposal = ActionProposal.objects.create(
            run=run,
            tool_call_id=str(uuid.uuid4()),
            action_key="deal.update_stage",
            sanitized_input={"stage_id": self.stage_next.id},
            risk_tier=RiskTier.LOW,
            status=ProposalStatus.PROPOSED,
        )

        initial_stage = self.deal.stage
        rejection_reason = "Customer declined moving to negotiation stage."

        service = RejectionService()
        result = service.reject(
            proposal_id=proposal.id,
            actor=self.chief_user,
            rejection_reason=rejection_reason,
        )

        proposal.refresh_from_db()
        self.assertEqual(proposal.status, ProposalStatus.REJECTED)
        self.assertEqual(proposal.rejection_reason, rejection_reason)
        self.assertEqual(proposal.rejected_by, self.chief_user)

        # INVARIANT: Target CRM object must undergo ZERO mutations
        self.deal.refresh_from_db()
        self.assertEqual(self.deal.stage, initial_stage)

    def test_redaction_service_pii_masking(self):
        """RedactionService masks sensitive fields (email, phone, token, credentials)."""
        payload = {
            "name": "Acme Corp",
            "email": "customer@acme.com",
            "phone": "+84912345678",
            "api_key": "secret_key_12345",
            "details": {
                "password": "supersecretpassword",
                "normal_field": "public_data",
            }
        }

        redacted = RedactionService.redact_dict(payload, actor=None)
        self.assertEqual(redacted["name"], "Acme Corp")
        self.assertEqual(redacted["email"], REDACTED_LABEL)
        self.assertEqual(redacted["phone"], REDACTED_LABEL)
        self.assertEqual(redacted["api_key"], REDACTED_LABEL)
        self.assertEqual(redacted["details"]["password"], REDACTED_LABEL)
        self.assertEqual(redacted["details"]["normal_field"], "public_data")

    def test_projection_service_action_queue(self):
        """GovernanceProjectionService projects ActionProposal into safe ProjectedProposal DTO."""
        run = AgentRun.objects.create(
            actor=self.operator_user,
            department=self.dept_sales,
            release=self.release,
            source_channel="test",
            idempotency_key_hash=hashlib.sha256(uuid.uuid4().bytes).hexdigest(),
            status=RunStatus.WAITING_HUMAN,
        )
        proposal = ActionProposal.objects.create(
            run=run,
            tool_call_id=str(uuid.uuid4()),
            action_key="deal.update_stage",
            sanitized_input={"stage_id": self.stage_next.id, "email": "customer@acme.com"},
            risk_tier=RiskTier.MEDIUM,
            status=ProposalStatus.PROPOSED,
        )

        actor_context = ActorContext.from_user(self.chief_user)
        projected = GovernanceProjectionService.project_proposal(
            proposal=proposal,
            actor=actor_context,
        )
        self.assertIsNotNone(projected)
        self.assertEqual(projected.id, str(proposal.id))
        self.assertEqual(projected.status, ProposalStatus.PROPOSED)
        self.assertTrue(projected.can_approve)
        self.assertTrue(projected.can_reject)

        # Batch projection
        projected_list = GovernanceProjectionService.project_queryset(
            proposals=[proposal],
            actor=actor_context,
        )
        self.assertEqual(len(projected_list), 1)
        self.assertEqual(projected_list[0].id, str(proposal.id))

    def test_release_cas_optimistic_concurrency(self):
        """ReleaseControlService validates expected version on promotion/rollback."""
        rel_v2 = AgentRelease.objects.create(
            name="Release 2.0.0",
            version="2.0.0",
            prompt_hash=hashlib.sha256(b"v2_prompt").hexdigest(),
            provider_hash=hashlib.sha256(b"v2_provider").hexdigest(),
            tool_hash=hashlib.sha256(b"v2_tool").hexdigest(),
            policy_hash=hashlib.sha256(b"v2_policy").hexdigest(),
            is_active=False,
        )

        # Activating v2 with CAS expected_version="2.0.0"
        result = ReleaseControlService.activate_release(
            release_id=rel_v2.id,
            expected_version="2.0.0",
            actor=self.admin_user,
        )

        self.assertTrue(result['success'])
        self.assertEqual(result['version'], "2.0.0")
        self.assertTrue(result['is_active'])
        self.release.refresh_from_db()
        self.assertFalse(self.release.is_active)
