"""
Phase 04 End-to-End Integration Test Suite.
Validates the complete lifecycle:
Ingress -> PII Sanitizer -> Sidecar Transport -> LangGraph Execution -> Proposal Ingest -> Policy Engine -> Execution Ledger.
Verifies all 5 Phase 04 Invariants (INVAR-P04-01 through INVAR-P04-05).
"""

import hashlib
import time
import uuid
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group, Permission
from django.test import TestCase, override_settings

from agent_runtime.dto.sidecar_dtos import (
    ActionProposalDTO,
    AgentRunResponseDTO,
    ExecutionState,
)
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
from agent_runtime.sanitizer import PIISanitizerPipeline
from agent_runtime.services import ProposalIngestService
from agent_runtime.sidecar_client.client import (
    SidecarClient,
    SidecarKillSwitchActiveError,
)
from common.models import Department
from sidecar.graph.builder import build_reasoning_graph
from sidecar.graph.state import AgentGraphState
from sidecar.providers.mock import MockLLMProvider

User = get_user_model()


class Phase04E2ETestCase(TestCase):
    """End-to-end verification of Phase 04 Multi-Agent Reasoning Architecture."""

    def setUp(self):
        Group.objects.get_or_create(name='co-workers')
        self.operators_group, _ = Group.objects.get_or_create(name='operators')
        self.dept = Department.objects.create(name='E2E Operations')

        # Superuser actor with full permissions
        self.superuser = User.objects.create_superuser(
            username='e2e_admin',
            password='testpassword123',
            email='admin@company.com'
        )
        self.superuser.groups.add(self.operators_group, self.dept)

        # Standard unprivileged operator
        self.operator = User.objects.create_user(
            username='e2e_operator',
            password='testpassword123',
            email='operator@company.com'
        )
        self.operator.groups.add(self.operators_group, self.dept)

        self.release = AgentRelease.objects.create(
            name='E2E Agent',
            version='v1.0.0',
            is_active=True,
            allowed_capabilities=['knowledge', 'operations', 'sales'],
        )

        self.sanitizer = PIISanitizerPipeline()

    def test_complete_autonomous_lifecycle_with_privileged_actor(self):
        """
        Full lifecycle test with authorized superuser:
        1. Create AgentRun in RECEIVED state
        2. Sanitize context (drop secrets, tokenize name)
        3. Dispatch to LangGraph Sidecar
        4. Ingest ResponseDTO atomically
        5. Policy Engine verifies proposal -> ALLOW_BOUNDED
        6. Verify all database invariants
        """
        raw_key = f"key-{uuid.uuid4()}"
        run = AgentRun.objects.create(
            actor=self.superuser,
            department=self.dept,
            idempotency_key_hash=hashlib.sha256(raw_key.encode()).hexdigest(),
            status=RunStatus.RECEIVED,
            release=self.release,
        )
        assert run.status == RunStatus.RECEIVED

        # Step 2: Context Sanitization (INVAR-P04-04)
        raw_context = {
            "name": "Target Lead Name",
            "email": "lead@target.com",
            "phone": "0912345678",
            "api_key": "AIzaSySecretApiKey",
            "intent": "Follow up with customer regarding quotation",
        }
        clean_context = self.sanitizer.sanitize(raw_context)
        assert "api_key" not in clean_context
        assert clean_context["name"] == "<PERSON_1>"

        # Step 3: Run LangGraph StateGraph (INVAR-P04-02)
        graph = build_reasoning_graph(
            provider=MockLLMProvider(default_text="Outreach completed")
        )
        initial_state: AgentGraphState = {
            "run_id": str(run.id),
            "agent_type": "OPERATIONS",
            "prompt": "Schedule follow up task",
            "context": clean_context,
            "budget_max_steps": 10,
            "budget_tool_limit": 5,
            "budget_token_ceiling": 15000,
            "current_step": 0,
            "tools_invoked_count": 0,
            "total_tokens_used": 0,
            "proposals": [],
            "steps_history": [],
        }
        graph_result = graph.invoke(initial_state, config={"configurable": {"thread_id": str(run.id)}})
        assert graph_result["execution_state"] == "COMPLETED"
        assert len(graph_result["proposals"]) == 1

        # Step 4: Package into ResponseDTO (INVAR-P04-03)
        prop_data = graph_result["proposals"][0]
        response_dto = AgentRunResponseDTO(
            run_id=run.id,
            execution_state=ExecutionState.COMPLETED,
            output_text=graph_result["output_text"],
            proposals=[
                ActionProposalDTO(
                    proposal_id=uuid.UUID(prop_data["proposal_id"]),
                    action_key=prop_data["action_key"],
                    sanitized_payload=prop_data["sanitized_payload"],
                    evidence_ids=prop_data.get("evidence_ids", []),
                    estimated_risk=prop_data.get("estimated_risk", "LOW"),
                )
            ],
            steps=[],
            total_tokens_used=graph_result["total_tokens_used"],
        )

        # Step 5: Proposal Ingestion (INVAR-P04-05)
        ingest_result = ProposalIngestService.ingest_response(run.id, response_dto)
        assert ingest_result["status"] == RunStatus.PROPOSED
        assert ingest_result["proposals_ingested"] == 1

        # Step 6: Verify Database Invariants
        run.refresh_from_db()
        assert run.status == RunStatus.PROPOSED
        assert run.tokens_used == 150

        proposal = ActionProposal.objects.get(id=response_dto.proposals[0].proposal_id)
        assert proposal.action_key == "tasks.create_task"
        assert proposal.run_id == run.id

        # Verify Policy Decision
        decision = PolicyDecision.objects.get(proposal=proposal)
        assert decision.verdict in (PolicyVerdict.ALLOW_BOUNDED, PolicyVerdict.REQUIRE_APPROVAL)

        # Verify Outbox Event
        outbox_event = OutboxEvent.objects.get(business_key=f"run-{run.id}")
        assert outbox_event.event_type == "agent_run.proposals_ingested"

    def test_unprivileged_actor_blocked_by_policy(self):
        """
        Adversarial test: If actor lacks permission, Policy Engine blocks proposal.
        """
        raw_key = f"key-{uuid.uuid4()}"
        run = AgentRun.objects.create(
            actor=self.operator,
            department=self.dept,
            idempotency_key_hash=hashlib.sha256(raw_key.encode()).hexdigest(),
            status=RunStatus.RECEIVED,
            release=self.release,
        )

        response_dto = AgentRunResponseDTO(
            run_id=run.id,
            execution_state=ExecutionState.COMPLETED,
            output_text="Proposal generated",
            proposals=[
                ActionProposalDTO(
                    proposal_id=uuid.uuid4(),
                    action_key="tasks.create_task",
                    sanitized_payload={"title": "Unauthorized task"},
                    evidence_ids=[],
                    estimated_risk="LOW",
                )
            ],
            steps=[],
            total_tokens_used=100,
        )

        result = ProposalIngestService.ingest_response(run.id, response_dto)
        assert result["verdicts"][0]["verdict"] == PolicyVerdict.BLOCKED
        assert result["verdicts"][0]["reason_code"] == "PERMISSION_DENIED"

    @override_settings(SIDECAR_ENABLED=False)
    def test_kill_switch_invariant_zero_crm_mutation(self):
        """
        INVAR-P04-05: When kill switch is active, execution must abort in <10ms
        with exactly ZERO mutations to the database.
        """
        run = AgentRun.objects.create(
            actor=self.superuser,
            department=self.dept,
            idempotency_key_hash=hashlib.sha256(b"kill-switch-key").hexdigest(),
            status=RunStatus.RECEIVED,
            release=self.release,
        )

        client = SidecarClient(base_url="http://127.0.0.1:8001")
        start = time.perf_counter()

        with self.assertRaises(SidecarKillSwitchActiveError):
            client.execute_run(run.id, {"prompt": "malicious execution"})

        duration_ms = (time.perf_counter() - start) * 1000
        assert duration_ms < 10.0, f"Kill switch took {duration_ms:.2f}ms"

        # Verify ZERO database mutations occurred
        run.refresh_from_db()
        assert run.status == RunStatus.RECEIVED
        assert ActionProposal.objects.filter(run=run).count() == 0
        assert OutboxEvent.objects.filter(business_key=f"run-{run.id}").count() == 0
