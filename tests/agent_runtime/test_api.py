import hashlib
import json
import uuid
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.test import Client, TestCase
from django.urls import reverse

from agent_runtime.models import (
    ActionProposal,
    AgentRelease,
    AgentRun,
    OutboxEvent,
    PolicyDecision,
    PolicyVerdict,
    ProposalStatus,
    RiskTier,
    RunStatus,
)
from common.models import Department, UserProfile

User = get_user_model()


class AgentRuntimeAPITestCase(TestCase):
    def setUp(self):
        self.client = Client()

        # Groups
        Group.objects.get_or_create(name='co-workers')
        self.operators_group, _ = Group.objects.get_or_create(name='operators')
        self.managers_group, _ = Group.objects.get_or_create(name='managers')

        # Departments (Department inherits from Group)
        self.dept_alpha = Department.objects.create(name='Department Alpha')
        self.dept_beta = Department.objects.create(name='Department Beta')

        # Operator in Dept Alpha
        self.operator_alpha = User.objects.create_user(
            username='operator_alpha',
            password='testpassword123',
            email='alpha@example.com'
        )
        self.operator_alpha.groups.add(self.operators_group, self.dept_alpha)

        # Operator in Dept Beta
        self.operator_beta = User.objects.create_user(
            username='operator_beta',
            password='testpassword123',
            email='beta@example.com'
        )
        self.operator_beta.groups.add(self.operators_group, self.dept_beta)

        # Manager in Dept Alpha
        self.manager = User.objects.create_user(
            username='manager_alpha',
            password='testpassword123',
            email='manager@example.com'
        )
        self.manager.groups.add(self.managers_group, self.dept_alpha)

        # Superuser
        self.admin = User.objects.create_superuser(
            username='admin_boss',
            password='testpassword123',
            email='admin@example.com'
        )

        # Agent Release
        self.release = AgentRelease.objects.create(
            name='Test Agent Release',
            version='v1.0.0',
            is_active=True
        )

    def test_ingress_requires_authentication(self):
        """Unauthenticated requests must be rejected with 401."""
        response = self.client.post(
            reverse('agent_runtime:agent_run_create'),
            data=json.dumps({"intent": "test"}),
            content_type='application/json',
            HTTP_IDEMPOTENCY_KEY='key-123'
        )
        self.assertEqual(response.status_code, 401)
        res_json = response.json()
        self.assertFalse(res_json['success'])
        self.assertEqual(res_json['error']['code'], 'AUTHENTICATION_REQUIRED')

    def test_ingress_missing_idempotency_key_400(self):
        """Missing Idempotency-Key header must be rejected with 400."""
        self.client.force_login(self.operator_alpha)
        response = self.client.post(
            reverse('agent_runtime:agent_run_create'),
            data=json.dumps({"intent": "test"}),
            content_type='application/json'
        )
        self.assertEqual(response.status_code, 400)
        res_json = response.json()
        self.assertEqual(res_json['error']['code'], 'MISSING_IDEMPOTENCY_KEY')

    def test_ingress_forbidden_client_authority_keys_invar_01(self):
        """
        Verify INVAR-01: Client cannot inject actor, department, or risk_level.
        Any such request must fail immediately with 400 VALIDATION_ERROR.
        """
        self.client.force_login(self.operator_alpha)
        forbidden_payloads = [
            {"actor": "hacked_user"},
            {"actor_id": 999},
            {"department": "Finance"},
            {"department_id": 42},
            {"risk_level": "LOW"},
        ]

        for payload in forbidden_payloads:
            response = self.client.post(
                reverse('agent_runtime:agent_run_create'),
                data=json.dumps(payload),
                content_type='application/json',
                HTTP_IDEMPOTENCY_KEY=f'key-{uuid.uuid4()}'
            )
            self.assertEqual(response.status_code, 400)
            res_json = response.json()
            self.assertEqual(res_json['error']['code'], 'VALIDATION_ERROR')
            self.assertIn('Server-derived authority violation', res_json['error']['message'])

    def test_ingress_success_creates_run_and_outbox_event(self):
        """Valid ingress request creates AgentRun and OutboxEvent (INVAR-04)."""
        self.client.force_login(self.operator_alpha)
        key = 'unique-key-001'

        response = self.client.post(
            reverse('agent_runtime:agent_run_create'),
            data=json.dumps({"intent": "process_request", "priority": "high"}),
            content_type='application/json',
            HTTP_IDEMPOTENCY_KEY=key
        )
        self.assertEqual(response.status_code, 201)
        res_json = response.json()
        self.assertTrue(res_json['success'])
        self.assertFalse(res_json['meta']['replayed'])

        run_id = res_json['data']['run_id']
        run = AgentRun.objects.get(id=run_id)
        self.assertEqual(run.actor, self.operator_alpha)
        self.assertEqual(run.status, RunStatus.RECEIVED)

        # Check transactional OutboxEvent
        outbox = OutboxEvent.objects.get(business_key=f"run:{run.id}")
        self.assertEqual(outbox.event_type, 'agent_run.created')

    def test_ingress_idempotency_replay_returns_cached_run(self):
        """Replaying with identical Idempotency-Key returns cached run (INVAR-03)."""
        self.client.force_login(self.operator_alpha)
        key = 'idempotent-key-repeat'

        # First call
        r1 = self.client.post(
            reverse('agent_runtime:agent_run_create'),
            data=json.dumps({"intent": "check"}),
            content_type='application/json',
            HTTP_IDEMPOTENCY_KEY=key
        )
        self.assertEqual(r1.status_code, 201)
        run_id1 = r1.json()['data']['run_id']

        # Replay call
        r2 = self.client.post(
            reverse('agent_runtime:agent_run_create'),
            data=json.dumps({"intent": "check"}),
            content_type='application/json',
            HTTP_IDEMPOTENCY_KEY=key
        )
        self.assertEqual(r2.status_code, 200)
        self.assertTrue(r2.json()['meta']['replayed'])
        self.assertEqual(r2.json()['data']['run_id'], run_id1)
        self.assertEqual(AgentRun.objects.filter(actor=self.operator_alpha).count(), 1)

    def test_agent_run_detail_department_isolation_perm_02(self):
        """
        Verify PERM-02: Operator Alpha cannot view runs created by Operator Beta in Department Beta.
        """
        run_beta = AgentRun.objects.create(
            actor=self.operator_beta,
            idempotency_key_hash=hashlib.sha256(b'beta-key').hexdigest(),
            context_hash='hash-beta',
            status=RunStatus.RECEIVED
        )

        # Operator Alpha tries to view Operator Beta's run -> 403 Forbidden
        self.client.force_login(self.operator_alpha)
        response = self.client.get(reverse('agent_runtime:agent_run_detail', kwargs={'run_id': run_beta.id}))
        self.assertEqual(response.status_code, 403)
        self.assertEqual(response.json()['error']['code'], 'FORBIDDEN')

        # Admin can view
        self.client.force_login(self.admin)
        response_admin = self.client.get(reverse('agent_runtime:agent_run_detail', kwargs={'run_id': run_beta.id}))
        self.assertEqual(response_admin.status_code, 200)

    def test_sidecar_proposal_ingress_invar_02_triggers_policy_engine(self):
        """
        Verify INVAR-02: Sidecar submits proposal and triggers PolicyEvaluator.
        """
        from django.contrib.auth.models import Permission
        add_task_perm = Permission.objects.get(codename='add_task')
        self.operator_alpha.user_permissions.add(add_task_perm)

        run = AgentRun.objects.create(
            actor=self.operator_alpha,
            idempotency_key_hash=hashlib.sha256(b'run-for-proposal').hexdigest(),
            status=RunStatus.RECEIVED
        )

        # 1. Low-risk proposal (task.create) -> Evaluates to ALLOW_BOUNDED -> APPROVED
        response_low = self.client.post(
            reverse('agent_runtime:sidecar_proposal', kwargs={'run_id': run.id}),
            data=json.dumps({
                "tool_call_id": "call_task_001",
                "action_key": "task.create",
                "sanitized_input": {
                    "name": "Follow up lead",
                    "department_id": self.dept_alpha.id
                }
            }),
            content_type='application/json'
        )
        self.assertEqual(response_low.status_code, 201)
        res_json_low = response_low.json()
        self.assertEqual(res_json_low['data']['verdict'], PolicyVerdict.ALLOW_BOUNDED)
        self.assertEqual(res_json_low['data']['status'], ProposalStatus.APPROVED)

        # 2. Duplicate tool_call_id replay
        response_dup = self.client.post(
            reverse('agent_runtime:sidecar_proposal', kwargs={'run_id': run.id}),
            data=json.dumps({
                "tool_call_id": "call_task_001",
                "action_key": "task.create",
            }),
            content_type='application/json'
        )
        self.assertEqual(response_dup.status_code, 200)
        self.assertTrue(response_dup.json()['meta']['replayed'])

    def test_governance_reconcile_only_for_needs_attention(self):
        """Proposals not in NEEDS_ATTENTION cannot be reconciled."""
        self.client.force_login(self.manager)
        run = AgentRun.objects.create(
            actor=self.operator_alpha,
            idempotency_key_hash=hashlib.sha256(b'run-reconcile-invalid').hexdigest(),
            status=RunStatus.RECEIVED
        )
        proposal = ActionProposal.objects.create(
            run=run,
            tool_call_id='call-already-approved',
            action_key='task.create',
            status=ProposalStatus.APPROVED
        )

        response = self.client.post(
            reverse('agent_runtime:governance_reconcile', kwargs={'proposal_id': proposal.id}),
            data=json.dumps({
                "resolution": "OVERRIDE_APPROVE",
                "evidence_note": "Valid audit note with sufficient length"
            }),
            content_type='application/json'
        )
        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.json()['error']['code'], 'INVALID_STATE')

    def test_governance_reconcile_requires_evidence_note_invar_05(self):
        """Reconciliation requires an evidence note >= 10 chars (INVAR-05)."""
        self.client.force_login(self.manager)
        run = AgentRun.objects.create(
            actor=self.operator_alpha,
            idempotency_key_hash=hashlib.sha256(b'run-reconcile-evidence').hexdigest(),
            status=RunStatus.NEEDS_ATTENTION
        )
        proposal = ActionProposal.objects.create(
            run=run,
            tool_call_id='call-needs-attn-1',
            action_key='crm.convert_request',
            status=ProposalStatus.PROPOSED
        )

        response = self.client.post(
            reverse('agent_runtime:governance_reconcile', kwargs={'proposal_id': proposal.id}),
            data=json.dumps({
                "resolution": "OVERRIDE_APPROVE",
                "evidence_note": "short"
            }),
            content_type='application/json'
        )
        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.json()['error']['code'], 'INSUFFICIENT_EVIDENCE')

    def test_governance_reconcile_permission_denied_for_operator(self):
        """Regular operator cannot reconcile proposals (403 Forbidden)."""
        self.client.force_login(self.operator_alpha)
        run = AgentRun.objects.create(
            actor=self.operator_alpha,
            idempotency_key_hash=hashlib.sha256(b'run-reconcile-perm').hexdigest(),
            status=RunStatus.NEEDS_ATTENTION
        )
        proposal = ActionProposal.objects.create(
            run=run,
            tool_call_id='call-needs-attn-2',
            action_key='crm.convert_request',
            status=ProposalStatus.PROPOSED
        )

        response = self.client.post(
            reverse('agent_runtime:governance_reconcile', kwargs={'proposal_id': proposal.id}),
            data=json.dumps({
                "resolution": "OVERRIDE_APPROVE",
                "evidence_note": "Manual review of failed payment"
            }),
            content_type='application/json'
        )
        self.assertEqual(response.status_code, 403)
        self.assertEqual(response.json()['error']['code'], 'FORBIDDEN')

    def test_governance_reconcile_success_with_manager_or_admin(self):
        """Manager reconciles proposal in NEEDS_ATTENTION successfully."""
        self.client.force_login(self.manager)
        run = AgentRun.objects.create(
            actor=self.operator_alpha,
            idempotency_key_hash=hashlib.sha256(b'run-reconcile-success').hexdigest(),
            status=RunStatus.NEEDS_ATTENTION
        )
        proposal = ActionProposal.objects.create(
            run=run,
            tool_call_id='call-needs-attn-3',
            action_key='crm.convert_request',
            status=ProposalStatus.PROPOSED
        )

        response = self.client.post(
            reverse('agent_runtime:governance_reconcile', kwargs={'proposal_id': proposal.id}),
            data=json.dumps({
                "resolution": "OVERRIDE_APPROVE",
                "evidence_note": "Verified customer signed agreement via DocuSign manual confirmation"
            }),
            content_type='application/json'
        )
        self.assertEqual(response.status_code, 200)
        res_json = response.json()
        self.assertTrue(res_json['success'])
        self.assertEqual(res_json['data']['status'], ProposalStatus.APPROVED)
        self.assertEqual(res_json['data']['run_status'], RunStatus.POLICY_CHECKED)

        proposal.refresh_from_db()
        self.assertEqual(proposal.status, ProposalStatus.APPROVED)

        # Audit OutboxEvent created
        outbox = OutboxEvent.objects.get(business_key=f"reconcile:{proposal.id}")
        self.assertEqual(outbox.event_type, 'governance.proposal_reconciled')
        self.assertEqual(outbox.payload['reconciled_by'], 'manager_alpha')
