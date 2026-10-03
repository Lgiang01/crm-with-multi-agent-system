import hashlib
import uuid
from django.contrib import admin
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.test import Client, RequestFactory, TestCase
from django.urls import reverse

from agent_runtime.admin import (
    ActionProposalAdmin,
    AgentReleaseAdmin,
    AgentRunAdmin,
    HandoffCaseAdmin,
    KnowledgeActivePointerAdmin,
    KnowledgeIndexRunAdmin,
    OutboxEventAdmin,
    PolicyDecisionAdmin,
    ToolInvocationAdmin,
)
from agent_runtime.models import (
    ActionProposal,
    AgentRelease,
    AgentRun,
    HandoffCase,
    KnowledgeActivePointer,
    KnowledgeIndexRun,
    OutboxEvent,
    PolicyDecision,
    PolicyVerdict,
    ProposalStatus,
    RiskTier,
    RunStatus,
    ToolInvocation,
)

User = get_user_model()


class ReadOnlyAdminCockpitTestCase(TestCase):
    def setUp(self):
        self.client = Client()
        self.factory = RequestFactory()

        # Groups & Users
        Group.objects.get_or_create(name='co-workers')
        self.admin_user = User.objects.create_superuser(
            username='admin_cockpit',
            password='testpassword123',
            email='admin@example.com'
        )

        self.staff_user = User.objects.create_user(
            username='staff_cockpit',
            password='testpassword123',
            email='staff@example.com',
            is_staff=True
        )

        # Setup mock data for verification
        self.release = AgentRelease.objects.create(
            name='Test Release v1',
            version='v1.0.0',
            is_active=True
        )
        self.run = AgentRun.objects.create(
            actor=self.admin_user,
            release=self.release,
            idempotency_key_hash=hashlib.sha256(b'key-admin-01').hexdigest(),
            context_hash='hash-ctx-01',
            status=RunStatus.WAITING_HUMAN
        )
        self.proposal = ActionProposal.objects.create(
            run=self.run,
            tool_call_id='call_proposal_admin_01',
            action_key='crm.convert_request',
            risk_tier=RiskTier.HIGH,
            status=ProposalStatus.PROPOSED,
            sanitized_input={'request_id': 10}
        )

    def test_all_nine_control_plane_models_registered(self):
        """Verify all 9 Control Plane models are registered in Django admin."""
        expected_models = [
            AgentRun,
            ActionProposal,
            PolicyDecision,
            ToolInvocation,
            OutboxEvent,
            AgentRelease,
            HandoffCase,
            KnowledgeIndexRun,
            KnowledgeActivePointer,
        ]
        for model_cls in expected_models:
            self.assertIn(
                model_cls,
                admin.site._registry,
                f"Model {model_cls.__name__} is not registered in admin site!"
            )

    def test_read_only_permissions_invar_06(self):
        """
        Verify INVAR-06 / NON-NEGOTIABLE RULE 6:
        Phase 03 Admin Cockpit must return False for add/change/delete permissions
        even for Superusers.
        """
        request = self.factory.get('/admin/')
        request.user = self.admin_user

        admin_classes = [
            ActionProposalAdmin(ActionProposal, admin.site),
            AgentRunAdmin(AgentRun, admin.site),
            PolicyDecisionAdmin(PolicyDecision, admin.site),
            ToolInvocationAdmin(ToolInvocation, admin.site),
            OutboxEventAdmin(OutboxEvent, admin.site),
            AgentReleaseAdmin(AgentRelease, admin.site),
            HandoffCaseAdmin(HandoffCase, admin.site),
            KnowledgeIndexRunAdmin(KnowledgeIndexRun, admin.site),
            KnowledgeActivePointerAdmin(KnowledgeActivePointer, admin.site),
        ]

        for model_admin in admin_classes:
            self.assertFalse(
                model_admin.has_add_permission(request),
                f"{model_admin.__class__.__name__} must NOT allow add permission"
            )
            self.assertFalse(
                model_admin.has_change_permission(request),
                f"{model_admin.__class__.__name__} must NOT allow change permission"
            )
            self.assertFalse(
                model_admin.has_delete_permission(request),
                f"{model_admin.__class__.__name__} must NOT allow delete permission"
            )
            self.assertIsNone(
                model_admin.actions,
                f"{model_admin.__class__.__name__} must NOT define interactive bulk actions"
            )

    def test_admin_html_has_zero_approve_or_reject_buttons(self):
        """
        CRITICAL INVARIANT: Phase 03 Admin Cockpit is strictly READ-ONLY.
        Zero Approve/Reject buttons must exist in HTML. Buttons appear only in Phase 05.
        """
        self.client.force_login(self.admin_user)

        # 1. Check Proposal Changelist View
        changelist_url = reverse('admin:agent_runtime_actionproposal_changelist')
        response_cl = self.client.get(changelist_url)
        self.assertEqual(response_cl.status_code, 200)
        html_cl = response_cl.content.decode('utf-8')

        # Assert no approval buttons
        self.assertNotIn('name="_approve"', html_cl)
        self.assertNotIn('name="approve"', html_cl)
        self.assertNotIn('name="_reject"', html_cl)
        self.assertNotIn('name="reject"', html_cl)
        self.assertNotIn('btn-approve', html_cl)
        self.assertNotIn('btn-reject', html_cl)

        # 2. Check Proposal Detail View (Change View)
        change_url = reverse('admin:agent_runtime_actionproposal_change', args=[self.proposal.id])
        response_ch = self.client.get(change_url)
        self.assertEqual(response_ch.status_code, 200)
        html_ch = response_ch.content.decode('utf-8')

        # Must not contain submit buttons for approve/reject
        self.assertNotIn('value="Approve"', html_ch)
        self.assertNotIn('value="Reject"', html_ch)
        self.assertNotIn('name="_approve"', html_ch)
        self.assertNotIn('name="_reject"', html_ch)
        # Because has_change_permission is False, default submit row is omitted
        self.assertNotIn('name="_save"', html_ch)

    def test_admin_changelist_empty_and_populated_states(self):
        """Verify changelist renders gracefully in both empty and populated states."""
        self.client.force_login(self.admin_user)

        # OutboxEvent empty state
        outbox_url = reverse('admin:agent_runtime_outboxevent_changelist')
        response_empty = self.client.get(outbox_url)
        self.assertEqual(response_empty.status_code, 200)
        self.assertIn('0 outbox events', response_empty.content.decode('utf-8').lower())

        # AgentRun populated state
        run_url = reverse('admin:agent_runtime_agentrun_changelist')
        response_run = self.client.get(run_url)
        self.assertEqual(response_run.status_code, 200)
        html_run = response_run.content.decode('utf-8')
        self.assertIn(str(self.run.id)[:8], html_run)
        self.assertIn('WAITING_HUMAN', html_run)
