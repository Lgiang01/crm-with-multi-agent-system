"""
Phase 09 Baseline Characterisation Tests: Sidecar State and StateGraph Architecture.
Captures the StateGraph topology, router logic, operations/sales agent schemas,
and Zero-DB AST isolation of the reasoning sidecar BEFORE Phase 09 Cited Sales Guidance changes.
"""

import ast
from pathlib import Path
from django.test import SimpleTestCase
from langgraph.checkpoint.memory import MemorySaver

from sidecar.graph.builder import (
    build_reasoning_graph,
    proposal_decision,
    route_decision,
)
from sidecar.graph.nodes import make_agent_node
from sidecar.graph.nodes.resume import handle_resume_node
from sidecar.graph.state import AgentGraphState
from sidecar.providers.mock import MockLLMProvider
from sidecar.schemas import (
    ExecutionState,
    SidecarAgentType,
)
from sidecar.schemas.operations import (
    CandidateMatchDTO,
    ConversionProposalDTO,
    DedupRankingDTO,
    RequestConversionPayloadDTO,
)


class TestPhase09SidecarStateBaseline(SimpleTestCase):
    """
    Characterisation tests capturing the StateGraph topology and schemas
    as configured at the end of Phase 08.
    """

    def setUp(self):
        self.mock_provider = MockLLMProvider(default_text="Baseline response.")
        self.checkpointer = MemorySaver()
        self.project_root = Path(__file__).resolve().parent.parent.parent
        self.sidecar_dir = self.project_root / "sidecar"

    def test_stategraph_topology_and_nodes_registered(self):
        """
        Verify the compiled StateGraph registers all 8 baseline nodes.
        Nodes: route, knowledge_agent, operations_agent, sales_agent,
               submit_proposal, wait_human, handle_resume, render_response.
        """
        graph = build_reasoning_graph(provider=self.mock_provider, checkpointer=self.checkpointer)

        # Graph node mapping inspection
        nodes = graph.get_graph().nodes
        expected_nodes = {
            "__start__",
            "__end__",
            "route",
            "knowledge_agent",
            "operations_agent",
            "sales_agent",
            "submit_proposal",
            "wait_human",
            "handle_resume",
            "render_response",
        }
        self.assertTrue(expected_nodes.issubset(set(nodes.keys())))

    def test_route_decision_logic(self):
        """
        Verify route_decision deterministically routes according to state:
        - FAILED execution_state -> render_response
        - resume decision -> handle_resume
        - agent_type OPERATIONS -> operations_agent
        - agent_type SALES_OUTREACH -> sales_agent
        - agent_type KNOWLEDGE_RETRIEVAL / default -> knowledge_agent
        """
        self.assertEqual(
            route_decision({"execution_state": "FAILED"}),
            "render_response",
        )
        self.assertEqual(
            route_decision({"decision": "APPROVED"}),
            "handle_resume",
        )
        self.assertEqual(
            route_decision({"resume_decision": "REJECTED"}),
            "handle_resume",
        )
        self.assertEqual(
            route_decision({"agent_type": "OPERATIONS"}),
            "operations_agent",
        )
        self.assertEqual(
            route_decision({"agent_type": "SALES_OUTREACH"}),
            "sales_agent",
        )
        self.assertEqual(
            route_decision({"agent_type": "KNOWLEDGE_RETRIEVAL"}),
            "knowledge_agent",
        )
        self.assertEqual(
            route_decision({}),  # Default fallback
            "knowledge_agent",
        )

    def test_proposal_decision_logic(self):
        """
        Verify proposal_decision routing:
        - FAILED state -> render_response
        - requires_human_approval True -> wait_human
        - requires_human_approval False -> render_response
        """
        self.assertEqual(
            proposal_decision({"execution_state": "FAILED"}),
            "render_response",
        )
        self.assertEqual(
            proposal_decision({"requires_human_approval": True}),
            "wait_human",
        )
        self.assertEqual(
            proposal_decision({"requires_human_approval": False}),
            "render_response",
        )

    def test_sales_agent_node_phase08_baseline_behavior(self):
        """
        Verify Phase 08 baseline sales_agent behavior:
        Currently generates a stub crm.create_lead action with HIGH risk and requires_human=True.
        Phase 09 will introduce Cited Sales Guidance with GraphRAG grounding.
        """
        sales_node = make_agent_node("SALES_OUTREACH", self.mock_provider)
        initial_state = {
            "current_step": 0,
            "prompt": "Evaluate outreach for potential customer",
            "context": {"lead_id": 99},
            "proposals": [],
        }
        res = sales_node(initial_state)

        self.assertEqual(res["requires_human_approval"], True)
        self.assertEqual(len(res["proposals"]), 1)
        prop = res["proposals"][0]
        self.assertEqual(prop["action_key"], "crm.create_lead")
        self.assertEqual(prop["estimated_risk"], "HIGH")

    def test_operations_agent_phase08_baseline_contracts(self):
        """
        Verify operations agent DTOs and contracts delivered in Phase 08.
        """
        # CandidateMatchDTO contract
        match_dto = CandidateMatchDTO(
            candidate_id=1,
            entity_type="Contact",
            confidence_score=1.0,
            match_type="EXACT",
            matched_fields=["email"],
            reasoning="Exact email match",
            is_exact_match_authority=True,
            email="test@crm.local",
        )
        self.assertEqual(match_dto.confidence_score, 1.0)
        self.assertTrue(match_dto.is_exact_match_authority)

        # DedupRankingDTO contract
        ranking_dto = DedupRankingDTO(
            request_id="req-1",
            candidates=[match_dto],
            mode="DRAFT",
            requires_human_approval=False,
        )
        self.assertFalse(ranking_dto.requires_human_approval)

        # ConversionProposalDTO contract
        conv_dto = ConversionProposalDTO(
            request_id="101",
            action_key="crm.convert_request",
            risk_tier="HIGH",
            proposed_payload={"target_entity_type": "Deal"},
            evidence_citations=["request:101"],
            requires_human_approval=True,
        )
        self.assertTrue(conv_dto.requires_human_approval)
        self.assertEqual(conv_dto.risk_tier, "HIGH")

    def test_sidecar_agent_type_enum_values(self):
        """Verify baseline SidecarAgentType enum membership."""
        self.assertEqual(SidecarAgentType.KNOWLEDGE_RETRIEVAL.value, "KNOWLEDGE_RETRIEVAL")
        self.assertEqual(SidecarAgentType.OPERATIONS.value, "OPERATIONS")
        self.assertEqual(SidecarAgentType.SALES_OUTREACH.value, "SALES_OUTREACH")

    def test_invar_p04_01_ast_guard_zero_crm_db_access_in_sidecar(self):
        """
        INVAR-P04-01: The entire sidecar codebase must strictly maintain ZERO Django
        and ZERO database imports to guarantee process and boundary isolation.
        """
        forbidden_modules = {
            "django",
            "crm",
            "tasks",
            "massmail",
            "help",
            "analytics",
            "psycopg",
            "psycopg2",
            "sqlite3",
            "sqlalchemy",
        }

        py_files = list(self.sidecar_dir.rglob("*.py"))
        self.assertGreater(len(py_files), 5, "sidecar directory must contain python source files")

        violations = []
        for py_file in py_files:
            content = py_file.read_text(encoding="utf-8")
            try:
                tree = ast.parse(content, filename=str(py_file))
            except SyntaxError as e:
                self.fail(f"Syntax error in {py_file}: {e}")

            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    for alias in node.names:
                        root_pkg = alias.name.split(".")[0]
                        if root_pkg in forbidden_modules:
                            violations.append(f"{py_file.name}:{node.lineno} imports '{alias.name}'")
                elif isinstance(node, ast.ImportFrom):
                    if node.module:
                        root_pkg = node.module.split(".")[0]
                        if root_pkg in forbidden_modules:
                            violations.append(f"{py_file.name}:{node.lineno} from '{node.module}'")

        self.assertEqual(
            violations,
            [],
            f"INVAR-P04-01 Violation: Forbidden DB/Django imports detected in sidecar:\n" + "\n".join(violations),
        )
