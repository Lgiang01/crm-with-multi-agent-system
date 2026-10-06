"""
tests/phase07_baseline/test_sidecar_state.py

Phase 07 Baseline Characterisation Suite: Sidecar StateGraph and DTO Contracts.
Captures verbatim Phase 06 baseline behavior for AI Reasoning Sidecar:
1. StateGraph compilation with MemorySaver checkpointer and exactly 8 business nodes:
   - route
   - knowledge_agent
   - operations_agent
   - sales_agent
   - submit_proposal
   - wait_human
   - handle_resume
   - render_response
2. Existing DTOs in sidecar/schemas/:
   - ContextBudgetDTO
   - SanitizedContextDTO
   - AgentRunRequestDTO
   - AgentRunResponseDTO
   - ActionProposalDTO
   - StepExecutionDTO
   Verifying fail-closed extra='forbid' and frozen=True immutability (INVAR-P04-03).
"""

import unittest
import uuid
from langgraph.checkpoint.memory import MemorySaver
from pydantic import ValidationError

from sidecar.graph.builder import build_reasoning_graph
from sidecar.providers.mock import MockLLMProvider
from sidecar.schemas import (
    ActionProposalDTO,
    AgentRunRequestDTO,
    AgentRunResponseDTO,
    ContextBudgetDTO,
    ExecutionState,
    SanitizedContextDTO,
    SidecarActionType,
    SidecarAgentType,
    StepExecutionDTO,
)


class TestPhase07SidecarStateBaseline(unittest.TestCase):
    """
    Verifies baseline StateGraph structure, nodes, checkpointer,
    and Pydantic v2 fail-closed schema invariants.
    """

    def setUp(self):
        self.mock_provider = MockLLMProvider(
            default_text="Phase 07 baseline reasoning trace.",
            simulated_tokens=64,
        )
        self.checkpointer = MemorySaver()

    def test_sidecar_stategraph_compile_with_memory_saver(self):
        """
        Verify Sidecar StateGraph compiles successfully with MemorySaver checkpointer.
        """
        graph = build_reasoning_graph(
            provider=self.mock_provider,
            checkpointer=self.checkpointer,
        )
        self.assertIsNotNone(graph)
        self.assertIsInstance(graph.checkpointer, MemorySaver)

    def test_sidecar_stategraph_has_exact_8_business_nodes(self):
        """
        Verify Sidecar StateGraph contains the exact 8 registered business nodes:
        - route
        - knowledge_agent
        - operations_agent
        - sales_agent
        - submit_proposal
        - wait_human
        - handle_resume
        - render_response
        """
        graph = build_reasoning_graph(
            provider=self.mock_provider,
            checkpointer=self.checkpointer,
        )

        expected_business_nodes = {
            "route",
            "knowledge_agent",
            "operations_agent",
            "sales_agent",
            "submit_proposal",
            "wait_human",
            "handle_resume",
            "render_response",
        }

        actual_nodes = set(graph.nodes.keys())

        # All 8 business nodes must be present
        for node_name in expected_business_nodes:
            self.assertIn(
                node_name,
                actual_nodes,
                f"Expected node '{node_name}' not found in StateGraph nodes: {actual_nodes}",
            )

        # Excluding LangGraph internal start/end nodes and Phase 10+ added nodes, baseline business nodes exist
        business_nodes_found = actual_nodes - {"__start__", "__end__"}
        self.assertEqual(
            business_nodes_found - {"deal_guidance_agent"},
            expected_business_nodes,
            f"StateGraph node set mismatch. Found: {business_nodes_found}",
        )

    def test_dto_context_budget_invariants(self):
        """
        Verify ContextBudgetDTO default bounds and fail-closed security invariants:
        - defaults: max_steps=10, tool_budget=5, token_ceiling=15000
        - bounds validation: ge/le constraints
        - extra='forbid'
        - frozen=True
        """
        budget = ContextBudgetDTO()
        self.assertEqual(budget.max_steps, 10)
        self.assertEqual(budget.tool_budget, 5)
        self.assertEqual(budget.token_ceiling, 15000)

        # Validation: bounds enforcement
        with self.assertRaises(ValidationError):
            ContextBudgetDTO(max_steps=0)  # ge=1

        with self.assertRaises(ValidationError):
            ContextBudgetDTO(max_steps=26)  # le=25

        with self.assertRaises(ValidationError):
            ContextBudgetDTO(tool_budget=-1)  # ge=0

        with self.assertRaises(ValidationError):
            ContextBudgetDTO(tool_budget=16)  # le=15

        with self.assertRaises(ValidationError):
            ContextBudgetDTO(token_ceiling=400)  # ge=500

        with self.assertRaises(ValidationError):
            ContextBudgetDTO(token_ceiling=60000)  # le=50000

        # INVAR-P04-03: extra='forbid'
        with self.assertRaises(ValidationError) as ctx:
            ContextBudgetDTO(unauthorized_field="malicious")
        self.assertIn("extra_forbidden", str(ctx.exception))

        # INVAR-P04-03: frozen=True
        with self.assertRaises(ValidationError) as ctx:
            budget.max_steps = 15
        self.assertIn("frozen_instance", str(ctx.exception))

    def test_dto_sanitized_context_invariants(self):
        """
        Verify SanitizedContextDTO defaults and fail-closed invariants:
        - defaults: target_id=None, target_revision=None, actor_role='operator', sanitized_attributes={}
        - extra='forbid'
        - frozen=True
        """
        ctx_dto = SanitizedContextDTO()
        self.assertIsNone(ctx_dto.target_id)
        self.assertIsNone(ctx_dto.target_revision)
        self.assertEqual(ctx_dto.actor_role, "operator")
        self.assertEqual(ctx_dto.sanitized_attributes, {})

        # Custom populated context
        custom_ctx = SanitizedContextDTO(
            target_id="target-product-99",
            target_revision="rev-hash-abc",
            actor_role="chief",
            sanitized_attributes={"category": "hardware", "scope": "sales"},
        )
        self.assertEqual(custom_ctx.target_id, "target-product-99")
        self.assertEqual(custom_ctx.target_revision, "rev-hash-abc")
        self.assertEqual(custom_ctx.actor_role, "chief")
        self.assertEqual(custom_ctx.sanitized_attributes["category"], "hardware")

        # INVAR-P04-03: extra='forbid'
        with self.assertRaises(ValidationError) as ctx:
            SanitizedContextDTO(injected_field="attack")
        self.assertIn("extra_forbidden", str(ctx.exception))

        # INVAR-P04-03: frozen=True
        with self.assertRaises(ValidationError) as ctx:
            custom_ctx.actor_role = "superoperator"
        self.assertIn("frozen_instance", str(ctx.exception))

    def test_dto_agent_run_request_invariants(self):
        """
        Verify AgentRunRequestDTO validation, required fields, and security invariants:
        - required: run_id, agent_type, prompt, context
        - optional/default: budget (ContextBudgetDTO())
        - extra='forbid'
        - frozen=True
        """
        run_id = uuid.uuid4()
        valid_request = AgentRunRequestDTO(
            run_id=run_id,
            agent_type=SidecarAgentType.KNOWLEDGE_RETRIEVAL,
            prompt="Retrieve product knowledge for inquiry",
            context=SanitizedContextDTO(target_id="prod-01"),
        )
        self.assertEqual(valid_request.run_id, run_id)
        self.assertEqual(valid_request.agent_type, SidecarAgentType.KNOWLEDGE_RETRIEVAL)
        self.assertEqual(valid_request.prompt, "Retrieve product knowledge for inquiry")
        self.assertEqual(valid_request.budget.max_steps, 10)

        # Prompt min_length=1 enforcement
        with self.assertRaises(ValidationError):
            AgentRunRequestDTO(
                run_id=run_id,
                agent_type=SidecarAgentType.KNOWLEDGE_RETRIEVAL,
                prompt="",
                context=SanitizedContextDTO(),
            )

        # INVAR-P04-03: extra='forbid'
        with self.assertRaises(ValidationError) as ctx:
            AgentRunRequestDTO(
                run_id=run_id,
                agent_type=SidecarAgentType.KNOWLEDGE_RETRIEVAL,
                prompt="Valid prompt",
                context=SanitizedContextDTO(),
                rogue_attribute="exploit",
            )
        self.assertIn("extra_forbidden", str(ctx.exception))

        # INVAR-P04-03: frozen=True
        with self.assertRaises(ValidationError) as ctx:
            valid_request.prompt = "Mutated prompt"
        self.assertIn("frozen_instance", str(ctx.exception))

    def test_dto_agent_run_response_invariants(self):
        """
        Verify AgentRunResponseDTO structure and security invariants:
        - required: run_id, execution_state, output_text
        - default lists: proposals=[], steps=[]
        - default total_tokens_used=0, error_message=None
        - extra='forbid'
        - frozen=True
        """
        run_id = uuid.uuid4()
        resp = AgentRunResponseDTO(
            run_id=run_id,
            execution_state=ExecutionState.COMPLETED,
            output_text="Product query successfully resolved.",
            total_tokens_used=88,
        )
        self.assertEqual(resp.run_id, run_id)
        self.assertEqual(resp.execution_state, ExecutionState.COMPLETED)
        self.assertEqual(resp.output_text, "Product query successfully resolved.")
        self.assertEqual(resp.proposals, [])
        self.assertEqual(resp.steps, [])
        self.assertEqual(resp.total_tokens_used, 88)
        self.assertIsNone(resp.error_message)

        # INVAR-P04-03: extra='forbid'
        with self.assertRaises(ValidationError) as ctx:
            AgentRunResponseDTO(
                run_id=run_id,
                execution_state=ExecutionState.COMPLETED,
                output_text="Test",
                total_tokens_used=10,
                unknown_extra_param=123,
            )
        self.assertIn("extra_forbidden", str(ctx.exception))

        # INVAR-P04-03: frozen=True
        with self.assertRaises(ValidationError) as ctx:
            resp.output_text = "Mutated response"
        self.assertIn("frozen_instance", str(ctx.exception))

    def test_dto_action_proposal_and_step_execution_invariants(self):
        """
        Verify ActionProposalDTO and StepExecutionDTO contracts.
        """
        prop_id = uuid.uuid4()
        proposal = ActionProposalDTO(
            proposal_id=prop_id,
            action_key="crm.update_product",
            sanitized_payload={"product_id": "p-1", "price": 100},
            evidence_ids=["evidence-doc-01"],
            estimated_risk="LOW",
        )
        self.assertEqual(proposal.proposal_id, prop_id)
        self.assertEqual(proposal.action_key, "crm.update_product")
        self.assertEqual(proposal.evidence_ids, ["evidence-doc-01"])
        self.assertEqual(proposal.estimated_risk, "LOW")

        # StepExecutionDTO
        step = StepExecutionDTO(
            step_index=0,
            node_name="knowledge_agent",
            tokens_consumed=42,
            duration_ms=125.5,
        )
        self.assertEqual(step.step_index, 0)
        self.assertEqual(step.node_name, "knowledge_agent")
        self.assertEqual(step.tokens_consumed, 42)
        self.assertEqual(step.duration_ms, 125.5)

        # Both enforce extra='forbid' and frozen=True
        with self.assertRaises(ValidationError):
            proposal.action_key = "mutated"

        with self.assertRaises(ValidationError):
            step.step_index = 1
