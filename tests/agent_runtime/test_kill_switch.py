import hashlib
import json
import time
import uuid
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.test import Client, TestCase, override_settings
from django.urls import reverse

from agent_runtime.kill_switch import (
    KillSwitchActiveError,
    is_control_plane_enabled,
)
from agent_runtime.ledger import claim_and_execute
from agent_runtime.models import (
    ActionProposal,
    AgentRun,
    OutboxEvent,
    OutboxStatus,
    ProposalStatus,
    RiskTier,
    RunStatus,
)
from agent_runtime.outbox.dispatcher import DispatcherWorker
from agent_runtime.policy.actor_context import ActorContext
from common.models import Department
from crm.models import Request

User = get_user_model()


class KillSwitchTestCase(TestCase):
    def setUp(self):
        self.client = Client()

        # Groups & Department
        Group.objects.get_or_create(name='co-workers')
        self.operators_group, _ = Group.objects.get_or_create(name='operators')
        self.managers_group, _ = Group.objects.get_or_create(name='managers')
        self.dept = Department.objects.create(name='Dept Operations')

        self.user = User.objects.create_user(
            username='op_killswitch',
            password='testpassword123',
            email='op@example.com'
        )
        self.user.groups.add(self.operators_group, self.dept)

        self.run = AgentRun.objects.create(
            actor=self.user,
            idempotency_key_hash=hashlib.sha256(b'key-kill-01').hexdigest(),
            context_hash='hash-01',
            status=RunStatus.RECEIVED
        )
        self.proposal = ActionProposal.objects.create(
            run=self.run,
            tool_call_id='call-kill-01',
            action_key='task.create',
            status=ProposalStatus.APPROVED,
            risk_tier=RiskTier.LOW,
            sanitized_input={'name': 'Task Kill', 'department_id': self.dept.id}
        )

    def test_kill_switch_enabled_by_default(self):
        """Verify CONTROL_PLANE_ENABLED is True by default."""
        self.assertTrue(is_control_plane_enabled())

    @override_settings(CONTROL_PLANE_ENABLED=False)
    def test_kill_switch_blocks_ingress_runs_api(self):
        """When kill switch is active, POST /api/v1/agent-runs returns 503."""
        self.client.force_login(self.user)
        response = self.client.post(
            reverse('agent_runtime:agent_run_create'),
            data=json.dumps({"intent": "test"}),
            content_type='application/json',
            HTTP_IDEMPOTENCY_KEY='key-test-503'
        )
        self.assertEqual(response.status_code, 503)
        res_json = response.json()
        self.assertFalse(res_json['success'])
        self.assertEqual(res_json['error']['code'], 'SERVICE_UNAVAILABLE')

    @override_settings(CONTROL_PLANE_ENABLED=False)
    def test_kill_switch_blocks_ingress_detail_api(self):
        """When kill switch is active, GET /api/v1/agent-runs/{id} returns 503."""
        self.client.force_login(self.user)
        response = self.client.get(
            reverse('agent_runtime:agent_run_detail', kwargs={'run_id': self.run.id})
        )
        self.assertEqual(response.status_code, 503)
        self.assertEqual(response.json()['error']['code'], 'SERVICE_UNAVAILABLE')

    @override_settings(CONTROL_PLANE_ENABLED=False)
    def test_kill_switch_blocks_sidecar_proposal_api(self):
        """When kill switch is active, POST /internal/v1/agent-runs/{id}/proposal returns 503."""
        response = self.client.post(
            reverse('agent_runtime:sidecar_proposal', kwargs={'run_id': self.run.id}),
            data=json.dumps({"tool_call_id": "call-02", "action_key": "task.create"}),
            content_type='application/json'
        )
        self.assertEqual(response.status_code, 503)
        self.assertEqual(response.json()['error']['code'], 'SERVICE_UNAVAILABLE')

    @override_settings(CONTROL_PLANE_ENABLED=False)
    def test_kill_switch_blocks_governance_reconcile_api(self):
        """When kill switch is active, POST /api/v1/governance/{id}/reconcile returns 503."""
        self.client.force_login(self.user)
        response = self.client.post(
            reverse('agent_runtime:governance_reconcile', kwargs={'proposal_id': self.proposal.id}),
            data=json.dumps({"resolution": "OVERRIDE_APPROVE", "evidence_note": "Long enough evidence note"}),
            content_type='application/json'
        )
        self.assertEqual(response.status_code, 503)
        self.assertEqual(response.json()['error']['code'], 'SERVICE_UNAVAILABLE')

    @override_settings(CONTROL_PLANE_ENABLED=False)
    def test_kill_switch_blocks_claim_and_execute(self):
        """When kill switch is active, claim_and_execute raises KillSwitchActiveError."""
        actor_context = ActorContext.from_user(self.user)
        with self.assertRaises(KillSwitchActiveError):
            claim_and_execute(
                proposal_id=self.proposal.id,
                idempotency_key='kill-key-claim',
                actor_context=actor_context
            )

    @override_settings(CONTROL_PLANE_ENABLED=False)
    def test_kill_switch_blocks_outbox_dispatcher(self):
        """When kill switch is active, Outbox Dispatcher skips batch execution."""
        event = OutboxEvent.objects.create(
            business_key=f"kill:{self.run.id}",
            event_type="test.event",
            payload={"test": True},
            status=OutboxStatus.PENDING
        )
        worker = DispatcherWorker()
        result = worker.run_once()
        self.assertEqual(result.processed_count, 0)
        self.assertEqual(result.failed_count, 0)
        # Event remains PENDING and unleased
        event.refresh_from_db()
        self.assertEqual(event.status, OutboxStatus.PENDING)

    @override_settings(CONTROL_PLANE_ENABLED=False)
    def test_kill_switch_latency_sub_second(self):
        """
        Verify sub-second rollback performance requirement (< 1s).
        The kill switch check must execute in < 100ms.
        """
        self.client.force_login(self.user)
        start_time = time.perf_counter()
        response = self.client.post(
            reverse('agent_runtime:agent_run_create'),
            data=json.dumps({"intent": "latency_test"}),
            content_type='application/json',
            HTTP_IDEMPOTENCY_KEY='key-latency'
        )
        duration_ms = (time.perf_counter() - start_time) * 1000
        self.assertEqual(response.status_code, 503)
        self.assertLess(duration_ms, 100.0, f"Kill switch took {duration_ms:.2f}ms, expected < 100ms")

    @override_settings(CONTROL_PLANE_ENABLED=False)
    def test_phase02_crm_transparent_when_kill_switch_disabled(self):
        """
        Verify that when Control Plane is disabled, Phase 02 CRM operations
        continue running 100% normally without any regression.
        """
        req = Request.objects.create(
            request_for='Direct CRM Request while CP Disabled',
            first_name='Bob',
            department=self.dept
        )
        self.assertIsNotNone(req.id)
        self.assertEqual(req.pending, True)
        self.assertEqual(req.first_name, 'Bob')

    def test_kill_switch_dynamic_toggle(self):
        """Verify dynamic toggling of CONTROL_PLANE_ENABLED has immediate effect."""
        self.client.force_login(self.user)

        # 1. Enabled: Can access run detail (200)
        with override_settings(CONTROL_PLANE_ENABLED=True):
            r1 = self.client.get(reverse('agent_runtime:agent_run_detail', kwargs={'run_id': self.run.id}))
            self.assertEqual(r1.status_code, 200)

        # 2. Disabled: Immediately blocked (503)
        with override_settings(CONTROL_PLANE_ENABLED=False):
            r2 = self.client.get(reverse('agent_runtime:agent_run_detail', kwargs={'run_id': self.run.id}))
            self.assertEqual(r2.status_code, 503)

        # 3. Re-enabled: Immediately accessible again (200)
        with override_settings(CONTROL_PLANE_ENABLED=True):
            r3 = self.client.get(reverse('agent_runtime:agent_run_detail', kwargs={'run_id': self.run.id}))
            self.assertEqual(r3.status_code, 200)
