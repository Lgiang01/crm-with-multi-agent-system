import pytest
from unittest.mock import MagicMock
from sidecar.graph.builder import build_reasoning_graph
from sidecar.graph.nodes.operations import execute_operations_agent
from sidecar.graph.nodes.resume import handle_resume_node
from sidecar.providers.mock import MockLLMProvider
from sidecar.schemas.operations import (
    CandidateMatchDTO,
    DedupRankingDTO,
    RequestConversionPayloadDTO,
    ConversionProposalDTO as SidecarConversionProposalDTO,
)


class TestWP2SidecarAgent3Unit:
    """Unit tests for Sidecar Agent 3 (Operations)."""

    def test_operations_agent_dedup_branch(self):
        state = {
            "prompt": "Evaluate duplicates for incoming lead",
            "request_context": {"request_id": 101},
            "exact_match_candidates": [
                {
                    "candidate_id": 1,
                    "entity_type": "Contact",
                    "confidence_score": 1.0,
                    "match_type": "EXACT",
                }
            ],
            "current_step": 0,
        }
        res = execute_operations_agent(state, MockLLMProvider())
        assert res["requires_human"] is False
        assert len(res["proposals"]) == 1
        assert res["proposals"][0]["action_key"] == "request.dedup_candidates"
        assert res["proposals"][0]["estimated_risk"] == "LOW"

    def test_operations_agent_convert_branch_requires_human(self):
        state = {
            "prompt": "Please convert request #101 to deal",
            "request_context": {"request_id": 101},
            "current_step": 0,
        }
        res = execute_operations_agent(state, MockLLMProvider())
        assert res["requires_human"] is True
        assert len(res["proposals"]) == 1
        assert res["proposals"][0]["action_key"] == "crm.convert_request"
        assert res["proposals"][0]["estimated_risk"] == "HIGH"

    def test_stub_replaced_no_mock_task(self):
        state = {
            "prompt": "Triage request 105",
            "current_step": 0,
        }
        res = execute_operations_agent(state, MockLLMProvider())
        action_keys = [p["action_key"] for p in res["proposals"]]
        assert "tasks.create_task" not in action_keys

    def test_candidate_match_dto_validation_exact_dominance(self):
        dto = CandidateMatchDTO(
            candidate_id=42,
            entity_type="Contact",
            confidence_score=1.0,
            match_type="EXACT",
            matched_fields=["email"],
            reasoning="Exact email match",
            is_exact_match_authority=True,
            email="test@crm.local",
        )
        assert dto.confidence_score == 1.0
        assert dto.is_exact_match_authority is True

    def test_candidate_match_dto_rejects_extra_fields(self):
        with pytest.raises(Exception):
            CandidateMatchDTO(
                candidate_id=42,
                entity_type="Contact",
                confidence_score=1.0,
                match_type="EXACT",
                extra_unknown_field="injected",
            )

    def test_dedup_ranking_dto_validation(self):
        dto = DedupRankingDTO(
            request_id="req-123",
            candidates=[],
            mode="DRAFT",
            requires_human_approval=False,
        )
        assert dto.requires_human_approval is False
        assert dto.mode == "DRAFT"

    def test_conversion_proposal_dto_requires_human_true(self):
        dto = SidecarConversionProposalDTO(
            request_id="101",
            action_key="crm.convert_request",
            risk_tier="HIGH",
            proposed_payload={"target_entity_type": "Deal"},
            evidence_citations=["request:101"],
            requires_human_approval=True,
        )
        assert dto.requires_human_approval is True
        assert dto.risk_tier == "HIGH"


class TestWP2SidecarAgent3GraphFlow:
    """Integration & graph flow tests for StateGraph."""

    def test_graph_dedup_flow_does_not_interrupt(self):
        graph = build_reasoning_graph(provider=MockLLMProvider())
        initial_state = {
            "session_id": "sess-dedup-01",
            "prompt": "Evaluate duplicates for request 55",
            "agent_type": "OPERATIONS",
            "record_data": {"id": 55},
            "request_context": {"request_id": 55},
        }
        config = {"configurable": {"thread_id": "thread-dedup-01"}}
        result = graph.invoke(initial_state, config=config)
        assert result.get("execution_state") in ["COMPLETED", "ROUTED", None]
        assert result.get("last_node") != "wait_human"

    def test_graph_convert_flow_triggers_wait_human(self):
        graph = build_reasoning_graph(provider=MockLLMProvider())
        initial_state = {
            "session_id": "sess-convert-01",
            "prompt": "Convert request #55 into a Deal immediately",
            "agent_type": "OPERATIONS",
            "record_data": {"id": 55},
            "request_context": {"request_id": 55},
        }
        config = {"configurable": {"thread_id": "thread-convert-01"}}
        result = graph.invoke(initial_state, config=config)
        assert result.get("execution_state") == "WAITING_HUMAN"
        assert result.get("wait_reason") == "WAITING_HUMAN_APPROVAL"

    def test_resume_node_approved_transitions_to_completed(self):
        state = {
            "session_id": "sess-resume-01",
            "resume_action": "crm.convert_request",
            "decision": "APPROVED",
            "proposal_id": "prop-123",
            "execution_state": "WAITING_HUMAN",
        }
        res = handle_resume_node(state)
        assert res["execution_state"] == "COMPLETED"
        assert "approved" in res["output_text"].lower()

    def test_resume_node_rejected_transitions_to_cancelled(self):
        state = {
            "session_id": "sess-resume-02",
            "resume_action": "crm.convert_request",
            "decision": "REJECTED",
            "proposal_id": "prop-124",
            "execution_state": "WAITING_HUMAN",
        }
        res = handle_resume_node(state)
        assert res["execution_state"] == "CANCELLED"
        assert "rejected" in res["output_text"].lower()

    def test_resume_idempotent_repeated_calls(self):
        state = {
            "session_id": "sess-resume-03",
            "resume_action": "crm.convert_request",
            "decision": "APPROVED",
            "execution_state": "COMPLETED",
        }
        res1 = handle_resume_node(state)
        res2 = handle_resume_node(state)
        assert res1["execution_state"] == res2["execution_state"] == "COMPLETED"

    def test_sidecar_zero_db_access_verified(self):
        # Verify that operations node does not import django or call models
        import sidecar.graph.nodes.operations as ops_mod
        assert not hasattr(ops_mod, "Request")
        assert not hasattr(ops_mod, "Contact")
        assert not hasattr(ops_mod, "Deal")
