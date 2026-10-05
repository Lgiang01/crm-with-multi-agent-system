"""
Phase 06 Baseline Characterisation Suite: Sidecar State.
Validates Sidecar architecture and contracts prior to Phase 06 changes:
- FastAPI metadata, health/ready probes, and registered route contracts.
- INVAR-P04-01: AST Guard enforcing Zero CRM DB access and Zero Django imports in sidecar.
- INVAR-P04-03: Pydantic v2 fail-closed schema validation with extra='forbid' and frozen=True.
- LangGraph reasoning graph execution and state transitions with MockLLMProvider.
- HITL /v1/agent-runs/{run_id}/resume endpoint contract with Ed25519 transport authentication.
"""

import ast
from pathlib import Path
import unittest
import uuid
from cryptography.hazmat.primitives.asymmetric import ed25519
from fastapi.testclient import TestClient
from langgraph.checkpoint.memory import MemorySaver
from pydantic import ValidationError

from sidecar.auth import JWTValidator, set_jwt_validator
from sidecar.auth.replay_cache import ReplayCache
from sidecar.graph.builder import build_reasoning_graph
from sidecar.graph.state import AgentGraphState
from sidecar.main import app
from sidecar.providers.mock import MockLLMProvider
from sidecar.schemas import (
    ActionProposalDTO,
    AgentRunRequestDTO,
    AgentRunResponseDTO,
    ContextBudgetDTO,
    ExecutionState,
    SanitizedContextDTO,
    SidecarAgentType,
    StepExecutionDTO,
)
from tests.sidecar.test_auth import create_token
import pytest


@pytest.mark.django_db
class TestPhase05SidecarStateBaseline(unittest.TestCase):
    """Characterisation tests for Phase 05 Sidecar subsystem."""

    def setUp(self):
        self.client = TestClient(app)
        self.project_root = Path(__file__).resolve().parent.parent.parent
        self.sidecar_dir = self.project_root / "sidecar"

    def test_sidecar_app_metadata_and_routes(self):
        """FastAPI app metadata and critical operational routes must match Phase 05 baseline."""
        openapi_paths = list(app.openapi()["paths"].keys())

        # Operational probes
        self.assertIn("/healthz", openapi_paths)
        self.assertIn("/readyz", openapi_paths)

        # Core agent execution and HITL resume endpoints
        self.assertIn("/v1/agent-runs/{run_id}", openapi_paths)
        self.assertIn("/v1/agent-runs/{run_id}/resume", openapi_paths)

        # Test healthz probe response
        resp = self.client.get("/healthz")
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertIn("status", data)
        self.assertEqual(data["status"], "healthy")

    def test_invar_p04_01_ast_guard_zero_crm_db_access(self):
        """
        INVAR-P04-01: Sidecar code must NEVER import Django, CRM apps, or database drivers.
        Scans AST of every python file in sidecar/.
        """
        forbidden_root_modules = {
            "django",
            "crm",
            "tasks",
            "massmail",
            "analytics",
            "help",
            "chat",
            "voip",
            "common",
            "settings",
            "webcrm",
            "agent_runtime",
            "psycopg",
            "psycopg2",
            "sqlalchemy",
        }

        sidecar_files = [
            p for p in self.sidecar_dir.rglob("*.py")
            if p.is_file() and "__pycache__" not in str(p)
        ]
        self.assertGreater(len(sidecar_files), 0, "Sidecar must contain Python files.")

        violations = []
        for filepath in sidecar_files:
            with open(filepath, "r", encoding="utf-8") as f:
                tree = ast.parse(f.read(), filename=str(filepath))

            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    for alias in node.names:
                        root_pkg = alias.name.split(".")[0]
                        if root_pkg in forbidden_root_modules:
                            violations.append(f"{filepath}:{node.lineno}: import {alias.name}")
                elif isinstance(node, ast.ImportFrom):
                    if node.module:
                        root_pkg = node.module.split(".")[0]
                        if root_pkg in forbidden_root_modules:
                            violations.append(f"{filepath}:{node.lineno}: from {node.module} import ...")

        self.assertEqual(
            len(violations),
            0,
            f"INVAR-P04-01 VIOLATION: Found forbidden imports in sidecar:\n" + "\n".join(violations),
        )

        # Verify sidecar/config.py contains no database credentials
        config_path = self.sidecar_dir / "config.py"
        self.assertTrue(config_path.exists())
        config_text = config_path.read_text(encoding="utf-8")
        self.assertNotIn("DATABASE_URL", config_text)
        self.assertNotIn("POSTGRES_DB", config_text)
        self.assertNotIn("POSTGRES_PASSWORD", config_text)

    def test_invar_p04_03_dto_fail_closed_validation(self):
        """INVAR-P04-03: DTO schemas must reject unknown fields (extra='forbid') and remain frozen."""
        run_id = uuid.uuid4()
        valid_req = AgentRunRequestDTO(
            run_id=run_id,
            agent_type=SidecarAgentType.KNOWLEDGE_RETRIEVAL,
            prompt="Find relevant policy for refunds",
            context=SanitizedContextDTO(
                target_id="req-123",
                target_revision="rev-abc",
                actor_role="manager",
                sanitized_attributes={"query": "refund policy"},
            ),
            budget=ContextBudgetDTO(max_steps=8, tool_budget=4, token_ceiling=10000),
        )
        self.assertEqual(valid_req.run_id, run_id)

        # Unknown field injection MUST raise ValidationError
        with self.assertRaises(ValidationError) as ctx:
            AgentRunRequestDTO(
                run_id=uuid.uuid4(),
                agent_type=SidecarAgentType.OPERATIONS,
                prompt="Test prompt",
                context=SanitizedContextDTO(),
                budget=ContextBudgetDTO(),
                unauthorized_extra_field="malicious_payload",
            )
        self.assertIn("extra_forbidden", str(ctx.exception))

        # Immutability check (frozen=True)
        budget = ContextBudgetDTO(max_steps=5)
        with self.assertRaises(ValidationError) as ctx:
            budget.max_steps = 10
        self.assertIn("frozen_instance", str(ctx.exception))

    def test_reasoning_graph_state_transitions(self):
        """Reasoning StateGraph executes and transitions state correctly using MockLLMProvider."""
        provider = MockLLMProvider(default_text="Mock reasoning completed.", simulated_tokens=100)
        checkpointer = MemorySaver()
        graph = build_reasoning_graph(provider=provider, checkpointer=checkpointer)

        run_id = str(uuid.uuid4())
        initial_state: AgentGraphState = {
            "run_id": run_id,
            "agent_type": "KNOWLEDGE_RETRIEVAL",
            "prompt": "Find knowledge about product A",
            "context": {"category": "hardware"},
            "budget_max_steps": 10,
            "budget_tool_limit": 5,
            "budget_token_ceiling": 15000,
            "current_step": 0,
            "tools_invoked_count": 0,
            "total_tokens_used": 0,
            "proposals": [],
            "steps_history": [],
        }

        config = {"configurable": {"thread_id": run_id}}
        result = graph.invoke(initial_state, config=config)

        self.assertEqual(result["execution_state"], "COMPLETED")
        self.assertEqual(result["output_text"], "Mock reasoning completed.")
        self.assertEqual(result["total_tokens_used"], 100)
        self.assertGreaterEqual(len(result["steps_history"]), 3)

        node_names = [s["node_name"] for s in result["steps_history"]]
        self.assertIn("route", node_names)
        self.assertIn("knowledge_retrieval_agent", node_names)
        self.assertIn("submit_proposal", node_names)
        self.assertIn("render_response", node_names)

    def test_resume_endpoint_authentication_and_contract(self):
        """HITL /v1/agent-runs/{run_id}/resume requires valid Ed25519 token and resumes state."""
        priv = ed25519.Ed25519PrivateKey.generate()
        pub = priv.public_key()
        validator = JWTValidator(public_key=pub, replay_cache=ReplayCache())
        set_jwt_validator(validator)

        run_id = uuid.uuid4()

        # Step 1: Missing auth token returns 401/403
        unauth_resp = self.client.post(
            f"/v1/agent-runs/{run_id}/resume",
            json={"run_id": str(run_id), "decision": "APPROVED"},
        )
        self.assertIn(unauth_resp.status_code, (401, 403))

        # Step 2: Initialize run that pauses at WAITING_HUMAN
        init_token = create_token(priv, sub=str(run_id))
        init_payload = {
            "run_id": str(run_id),
            "agent_type": "SALES_OUTREACH",
            "prompt": "Prepare outreach to lead",
            "context": {
                "target_id": "lead-01",
                "actor_role": "operator",
                "sanitized_attributes": {},
            },
            "budget": {
                "max_steps": 10,
                "tool_budget": 5,
                "token_ceiling": 15000,
            },
        }

        init_resp = self.client.post(
            f"/v1/agent-runs/{run_id}",
            json=init_payload,
            headers={"Authorization": f"Bearer {init_token}"},
        )
        self.assertEqual(init_resp.status_code, 200)
        init_data = init_resp.json()
        self.assertEqual(init_data["execution_state"], "WAITING_HUMAN")
        self.assertGreater(len(init_data["proposals"]), 0)
        proposal_id = init_data["proposals"][0]["proposal_id"]

        # Step 3: Resume with APPROVED decision and fresh JTI token
        resume_token = create_token(priv, sub=str(run_id), jti=str(uuid.uuid4()))
        resume_payload = {
            "run_id": str(run_id),
            "proposal_id": proposal_id,
            "tool_call_id": "call-mock-01",
            "decision": "APPROVED",
            "ledger_status": "COMMITTED",
            "result_payload": {"committed": True},
        }

        resume_resp = self.client.post(
            f"/v1/agent-runs/{run_id}/resume",
            json=resume_payload,
            headers={"Authorization": f"Bearer {resume_token}"},
        )
        self.assertEqual(resume_resp.status_code, 200)
        resume_data = resume_resp.json()
        self.assertEqual(resume_data["execution_state"], "COMPLETED")
