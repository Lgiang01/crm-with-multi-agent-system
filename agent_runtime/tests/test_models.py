import hashlib
import uuid
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.core.exceptions import PermissionDenied
from django.db import IntegrityError
from django.test import TestCase

from agent_runtime.models import (
    ActionProposal,
    AgentRelease,
    AgentRun,
    HandoffCase,
    HandoffStatus,
    IndexRunStatus,
    IndexSlot,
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

User = get_user_model()


class AgentRuntimeModelsTestCase(TestCase):
    def setUp(self):
        Group.objects.get_or_create(name='co-workers')
        self.user = User.objects.create_user(
            username='operator1',
            password='testpassword123',
            email='operator1@example.com'
        )
        self.release = AgentRelease.objects.create(
            name='Standard CRM Agent Release',
            version='v1.0.0',
            is_active=True,
            allowed_capabilities=['knowledge', 'operations', 'sales'],
            egress_allowlist=['https://api.example.com']
        )
        self.run = AgentRun.objects.create(
            actor=self.user,
            idempotency_key_hash=hashlib.sha256(b'req-key-001').hexdigest(),
            context_hash=hashlib.sha256(b'context-payload').hexdigest(),
            release=self.release,
            status=RunStatus.RECEIVED
        )

    def test_policy_decision_append_only_save_and_delete(self):
        """
        Verify INVAR: PolicyDecision is strictly append-only.
        Calling save() on an existing record or calling delete() must raise PermissionDenied.
        """
        decision = PolicyDecision.objects.create(
            run=self.run,
            verdict=PolicyVerdict.REQUIRE_APPROVAL,
            reason_code='STAGE_CHANGE_REQUIRES_HUMAN',
            policy_version='1.0.0',
            scope_hash='scope-hash-123'
        )
        self.assertIsNotNone(decision.id)
        self.assertIsNotNone(decision.decided_at)

        # 1. Modifying and calling save() must raise PermissionDenied
        decision.reason_code = 'ATTEMPT_MODIFICATION'
        with self.assertRaises(PermissionDenied):
            decision.save()

        # 2. Calling delete() on instance must raise PermissionDenied
        with self.assertRaises(PermissionDenied):
            decision.delete()

        # 3. Bulk update on QuerySet must raise PermissionDenied
        with self.assertRaises(PermissionDenied):
            PolicyDecision.objects.filter(pk=decision.pk).update(reason_code='BULK_HACK')

        # 4. Bulk delete on QuerySet must raise PermissionDenied
        with self.assertRaises(PermissionDenied):
            PolicyDecision.objects.filter(pk=decision.pk).delete()

        # Confirm data remains intact
        refreshed = PolicyDecision.objects.get(pk=decision.pk)
        self.assertEqual(refreshed.reason_code, 'STAGE_CHANGE_REQUIRES_HUMAN')

    def test_agent_run_idempotency_unique_constraint(self):
        """Verify actor + idempotency_key_hash enforces uniqueness."""
        with self.assertRaises(IntegrityError):
            AgentRun.objects.create(
                actor=self.user,
                idempotency_key_hash=hashlib.sha256(b'req-key-001').hexdigest(),
                release=self.release,
                status=RunStatus.RECEIVED
            )

    def test_action_proposal_and_tool_call_uniqueness(self):
        """Verify run + tool_call_id enforces uniqueness on ActionProposal."""
        proposal = ActionProposal.objects.create(
            run=self.run,
            tool_call_id='call_convert_request_001',
            action_key='crm.convert_request',
            risk_tier=RiskTier.HIGH,
            sanitized_input={'request_id': 101, 'deal_name': 'New Deal'}
        )
        self.assertIsNotNone(proposal.id)
        self.assertEqual(proposal.status, ProposalStatus.PROPOSED)

        # Duplicate tool_call_id under same run must raise IntegrityError
        with self.assertRaises(IntegrityError):
            ActionProposal.objects.create(
                run=self.run,
                tool_call_id='call_convert_request_001',
                action_key='crm.convert_request',
                risk_tier=RiskTier.HIGH
            )

    def test_tool_invocation_ledger_with_claim(self):
        """Verify ToolInvocation has OneToOne relationship with proposal and claim token."""
        proposal = ActionProposal.objects.create(
            run=self.run,
            tool_call_id='call_deal_stage_002',
            action_key='crm.update_deal_stage',
            risk_tier=RiskTier.MEDIUM
        )
        invocation = ToolInvocation.objects.create(
            run=self.run,
            proposal=proposal,
            tool_call_id=proposal.tool_call_id,
            claim_token='claim-token-uuid-123',
            command_name='update_deal_stage',
            status=LedgerStatus.CLAIMED
        )
        self.assertIsNotNone(invocation.id)
        self.assertEqual(invocation.proposal, proposal)
        self.assertEqual(proposal.tool_invocation, invocation)

        # OneToOne constraint violation
        with self.assertRaises(IntegrityError):
            ToolInvocation.objects.create(
                run=self.run,
                proposal=proposal,
                tool_call_id='call_deal_stage_003',
                command_name='update_deal_stage'
            )

    def test_outbox_event_creation(self):
        """Verify OutboxEvent transactional outbox record creation."""
        event = OutboxEvent.objects.create(
            business_key=f"run:{self.run.id}",
            event_type="agent_run.created",
            payload={"run_id": str(self.run.id), "status": self.run.status},
            redaction_class="STRICT_PII",
            status=OutboxStatus.PENDING
        )
        self.assertIsNotNone(event.event_id)
        self.assertEqual(event.retry_count, 0)

    def test_agent_release_uniqueness(self):
        """Verify release version uniqueness."""
        with self.assertRaises(IntegrityError):
            AgentRelease.objects.create(
                name='Duplicate Release',
                version='v1.0.0'
            )

    def test_handoff_case_one_to_one_with_run(self):
        """Verify HandoffCase has OneToOne relationship with AgentRun."""
        case = HandoffCase.objects.create(
            run=self.run,
            case_number='CASE-20261002-001',
            status=HandoffStatus.PENDING,
            reason_code='POLICY_BLOCK',
            summary='Escalated to human operator'
        )
        self.assertIsNotNone(case.id)
        self.assertEqual(self.run.handoff_case, case)

        with self.assertRaises(IntegrityError):
            HandoffCase.objects.create(
                run=self.run,
                case_number='CASE-20261002-002',
                reason_code='ANOTHER_REASON'
            )

    def test_knowledge_index_blue_green_and_cas_pointer(self):
        """Verify KnowledgeIndexRun Blue/Green slots and KnowledgeActivePointer with CAS token."""
        index_run = KnowledgeIndexRun.objects.create(
            slot=IndexSlot.BLUE,
            model_name='text-embedding-004',
            dimensions=768,
            status=IndexRunStatus.ACTIVE
        )
        pointer = KnowledgeActivePointer.objects.create(
            scope='crm_help',
            active_run=index_run,
            version=1,
            version_token=str(uuid.uuid4())
        )
        self.assertEqual(pointer.scope, 'crm_help')
        self.assertEqual(pointer.active_run.slot, IndexSlot.BLUE)
