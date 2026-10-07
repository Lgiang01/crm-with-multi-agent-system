"""
tests/phase10/test_wp2_sidecar_deal.py

Test Suite for Phase 10 WP2: Sidecar Deal Guidance Node & Schemas Specialist.
Covers:
- DealQueryType, DealGuidanceStatus enums
- DealGuidanceRequestDTO, DealGuidanceResponseDTO, DealNextStepDraftDTO,
  DealStageProposalDTO, DealCloseProposalDTO (Pydantic V2, extra='forbid', frozen=True)
- SidecarAgentType.SALES_DEAL_GUIDANCE & SidecarActionType (CRM_UPDATE_DEAL_STAGE, CRM_CLOSE_DEAL, DEAL_NEXT_STEP_DRAFT) registration
- Schema exports in sidecar.schemas
- INVAR-P04-01: Zero DB access from sidecar (AST validation)
- INVAR-P10-01: Every output is strictly untrusted observation/draft (is_draft=True)
- INVAR-P10-02: Sidecar cannot classify stage_classification
- INVAR-P10-03: Sidecar cannot decide requires_dual_approval
- INVAR-P10-04: Sidecar cannot infer win_closing_date or payment received
- Fail-Closed on Evidence Gap (0 token, 0 LLM call, confidence=0.0)
- Policy Conflict Check -> HANDOFF_REQUIRED (confidence=0.5)
- 4 Query Types: SUMMARY, NEXT_STEP, STAGE_PROPOSAL, CLOSE_PROPOSAL
- StateGraph routing & end-to-end execution
"""

import ast
from pathlib import Path
import unittest
from unittest.mock import MagicMock
from pydantic import ValidationError

from sidecar.graph.builder import (
    build_reasoning_graph,
    proposal_decision,
    route_decision,
)
from sidecar.graph.nodes import (
    deal_guidance_agent,
    execute_deal_guidance_agent,
    make_agent_node,
    make_deal_guidance_node,
)
from sidecar.graph.nodes.deal_guidance import DEAL_GUIDANCE_SYSTEM_PROMPT
from sidecar.graph.state import AgentGraphState
from sidecar.providers.base import BaseLLMProvider, LLMResponse, LLMUsage
from sidecar.providers.mock import MockLLMProvider
from sidecar.schemas import (
    CitationDTO,
    DealCloseProposalDTO,
    DealGuidanceRequestDTO,
    DealGuidanceResponseDTO,
    DealGuidanceStatus,
    DealNextStepDraftDTO,
    DealQueryType,
    DealStageProposalDTO,
    SidecarActionType,
    SidecarAgentType,
    UncertaintyTier,
    compute_context_hash,
)


class TestWP2DealGuidanceSchemas(unittest.TestCase):
    """Unit tests for Sidecar Deal Guidance schemas and DTO contracts."""

    def test_01_deal_query_type_enum(self):
        """Verify DealQueryType enum members and string representations."""
        self.assertEqual(DealQueryType.SUMMARY.value, "SUMMARY")
        self.assertEqual(DealQueryType.NEXT_STEP.value, "NEXT_STEP")
        self.assertEqual(DealQueryType.STAGE_PROPOSAL.value, "STAGE_PROPOSAL")
        self.assertEqual(DealQueryType.CLOSE_PROPOSAL.value, "CLOSE_PROPOSAL")
        self.assertEqual(len(DealQueryType), 4)

    def test_02_deal_guidance_status_enum(self):
        """Verify DealGuidanceStatus enum members and string representations."""
        self.assertEqual(DealGuidanceStatus.SUCCESS.value, "SUCCESS")
        self.assertEqual(DealGuidanceStatus.NO_RELEVANT_KNOWLEDGE.value, "NO_RELEVANT_KNOWLEDGE")
        self.assertEqual(DealGuidanceStatus.HANDOFF_REQUIRED.value, "HANDOFF_REQUIRED")
        self.assertEqual(len(DealGuidanceStatus), 3)

    def test_03_sidecar_enums_registration(self):
        """Verify SALES_DEAL_GUIDANCE and deal action keys are registered in Sidecar enums."""
        self.assertIn("SALES_DEAL_GUIDANCE", [e.value for e in SidecarAgentType])
        self.assertEqual(SidecarAgentType.SALES_DEAL_GUIDANCE.value, "SALES_DEAL_GUIDANCE")

        self.assertIn("CRM_UPDATE_DEAL_STAGE", [a.name for a in SidecarActionType])
        self.assertEqual(SidecarActionType.CRM_UPDATE_DEAL_STAGE.value, "crm.update_deal_stage")

        self.assertIn("CRM_CLOSE_DEAL", [a.name for a in SidecarActionType])
        self.assertEqual(SidecarActionType.CRM_CLOSE_DEAL.value, "crm.close_deal")

        self.assertIn("DEAL_NEXT_STEP_DRAFT", [a.name for a in SidecarActionType])
        self.assertEqual(SidecarActionType.DEAL_NEXT_STEP_DRAFT.value, "deal.next_step_draft")

    def test_04_sidecar_schemas_exports(self):
        """Verify all Deal Guidance DTOs and Enums are exported from sidecar.schemas."""
        import sidecar.schemas as sc

        self.assertTrue(hasattr(sc, "DealGuidanceRequestDTO"))
        self.assertTrue(hasattr(sc, "DealGuidanceResponseDTO"))
        self.assertTrue(hasattr(sc, "DealNextStepDraftDTO"))
        self.assertTrue(hasattr(sc, "DealStageProposalDTO"))
        self.assertTrue(hasattr(sc, "DealCloseProposalDTO"))
        self.assertTrue(hasattr(sc, "DealQueryType"))
        self.assertTrue(hasattr(sc, "DealGuidanceStatus"))

    def test_05_deal_guidance_request_dto_valid(self):
        """Verify valid instantiation of DealGuidanceRequestDTO."""
        req = DealGuidanceRequestDTO(
            deal_id=101,
            query_type="STAGE_PROPOSAL",
            deal_context={"name": "Enterprise Renewal", "value": 50000},
            actor_context={"username": "iamsales", "department_id": 2},
            target_stage_id=4,
            close_reason=None,
        )
        self.assertEqual(req.deal_id, 101)
        self.assertEqual(req.query_type, DealQueryType.STAGE_PROPOSAL)
        self.assertEqual(req.target_stage_id, 4)
        self.assertEqual(req.deal_context["name"], "Enterprise Renewal")

    def test_06_deal_guidance_request_dto_extra_forbid(self):
        """Verify extra fields are strictly forbidden on DealGuidanceRequestDTO."""
        with self.assertRaises(ValidationError) as ctx:
            DealGuidanceRequestDTO(
                deal_id=101,
                query_type="SUMMARY",
                forbidden_extra="not_allowed",
            )
        self.assertIn("extra_forbidden", str(ctx.exception))

    def test_07_deal_guidance_request_dto_frozen(self):
        """Verify frozen immutability of DealGuidanceRequestDTO."""
        req = DealGuidanceRequestDTO(deal_id=101, query_type="SUMMARY")
        with self.assertRaises(ValidationError):
            req.deal_id = 999  # mutating frozen instance

    def test_08_deal_guidance_request_dto_query_type_normalization_and_validation(self):
        """Verify case-insensitive normalization and validation of query_type."""
        req = DealGuidanceRequestDTO(deal_id=101, query_type="summary")
        self.assertEqual(req.query_type, DealQueryType.SUMMARY)

        with self.assertRaises(ValidationError) as ctx:
            DealGuidanceRequestDTO(deal_id=101, query_type="INVALID_TYPE")
        self.assertIn("Invalid query_type", str(ctx.exception))

    def test_09_deal_next_step_draft_dto_invariants(self):
        """Verify DealNextStepDraftDTO validation and INVAR-P10-01 (is_draft=True)."""
        draft = DealNextStepDraftDTO(
            deal_id=55,
            recommended_action="Gửi email nhắc nhở về bản đề xuất giải pháp",
            target_date="2026-10-15",
            rationale="Khách hàng cần phản hồi trước hạn cuối quý.",
            citation_ids=["cite_doc_1"],
        )
        self.assertEqual(draft.deal_id, 55)
        self.assertTrue(draft.is_draft)

        # Extra forbidden
        with self.assertRaises(ValidationError):
            DealNextStepDraftDTO(
                deal_id=55,
                recommended_action="Follow up",
                extra_field="bad",
            )

        # INVAR-P10-01: is_draft must be True
        with self.assertRaises(ValidationError) as ctx:
            DealNextStepDraftDTO(
                deal_id=55,
                recommended_action="Follow up",
                is_draft=False,
            )
        self.assertIn("INVAR-P10-01", str(ctx.exception))

    def test_10_deal_stage_proposal_dto_invariants(self):
        """Verify DealStageProposalDTO validation and INVAR-P10-01 (is_draft=True)."""
        proposal = DealStageProposalDTO(
            deal_id=88,
            target_stage_id=3,
            reason="Đã hoàn thành demo và tiếp nhận yêu cầu báo giá.",
            citation_ids=["cite_demo_done"],
        )
        self.assertEqual(proposal.deal_id, 88)
        self.assertEqual(proposal.target_stage_id, 3)
        self.assertTrue(proposal.is_draft)

        # INVAR-P10-01: is_draft must be True
        with self.assertRaises(ValidationError) as ctx:
            DealStageProposalDTO(
                deal_id=88,
                target_stage_id=3,
                is_draft=False,
            )
        self.assertIn("INVAR-P10-01", str(ctx.exception))

        # Extra forbidden
        with self.assertRaises(ValidationError):
            DealStageProposalDTO(
                deal_id=88,
                target_stage_id=3,
                extra="forbidden",
            )

    def test_11_deal_close_proposal_dto_invariants(self):
        """Verify DealCloseProposalDTO validation and INVAR-P10-01 (is_draft=True)."""
        close_prop = DealCloseProposalDTO(
            deal_id=99,
            closing_reason_id=5,
            closing_reason_code="LOST_BUDGET",
            reason="Khách hàng cắt giảm ngân sách công nghệ năm 2026.",
            citation_ids=["cite_budget_cut"],
        )
        self.assertEqual(close_prop.deal_id, 99)
        self.assertEqual(close_prop.closing_reason_id, 5)
        self.assertTrue(close_prop.is_draft)

        # INVAR-P10-01: is_draft must be True
        with self.assertRaises(ValidationError) as ctx:
            DealCloseProposalDTO(
                deal_id=99,
                is_draft=False,
            )
        self.assertIn("INVAR-P10-01", str(ctx.exception))

        # Extra forbidden
        with self.assertRaises(ValidationError):
            DealCloseProposalDTO(
                deal_id=99,
                extra="forbidden",
            )

    def test_12_deal_guidance_response_dto_valid(self):
        """Verify valid instantiation of DealGuidanceResponseDTO."""
        resp = DealGuidanceResponseDTO(
            status=DealGuidanceStatus.SUCCESS,
            summary="Tóm tắt tình hình deal 101 dựa trên tài liệu đính kèm.",
            confidence=0.92,
            uncertainty_tier=UncertaintyTier.LOW,
            key_assumptions=["Khách hàng có ngân sách Q4."],
            citations=["cite_1", "cite_2"],
        )
        self.assertEqual(resp.status, DealGuidanceStatus.SUCCESS)
        self.assertEqual(resp.confidence, 0.92)
        self.assertTrue(resp.is_draft)
        self.assertEqual(resp.grounded_citation_ids, ["cite_1", "cite_2"])

    def test_13_deal_guidance_response_dto_extra_forbid_and_frozen(self):
        """Verify extra forbidden and frozen behavior on DealGuidanceResponseDTO."""
        with self.assertRaises(ValidationError) as ctx:
            DealGuidanceResponseDTO(
                status=DealGuidanceStatus.SUCCESS,
                summary="Valid",
                unrecognized_field=123,
            )
        self.assertIn("extra_forbidden", str(ctx.exception))

        resp = DealGuidanceResponseDTO(status=DealGuidanceStatus.SUCCESS)
        with self.assertRaises(ValidationError):
            resp.confidence = 0.5

    def test_14_deal_guidance_response_dto_invar_p10_01_is_draft(self):
        """INVAR-P10-01: is_draft must always be True on DealGuidanceResponseDTO."""
        with self.assertRaises(ValidationError) as ctx:
            DealGuidanceResponseDTO(
                status=DealGuidanceStatus.SUCCESS,
                is_draft=False,
            )
        self.assertIn("INVAR-P10-01", str(ctx.exception))

    def test_15_deal_guidance_response_dto_invar_p10_02_p10_03_stage_classification_forbidden(self):
        """INVAR-P10-02 & INVAR-P10-03: stage_proposal cannot contain server-authoritative classification."""
        with self.assertRaises(ValidationError) as ctx:
            DealGuidanceResponseDTO(
                status=DealGuidanceStatus.SUCCESS,
                stage_proposal={
                    "deal_id": 1,
                    "target_stage_id": 4,
                    "stage_classification": "SUCCESS_STAGE",  # FORBIDDEN
                },
            )
        self.assertIn("INVAR-P10-02/INVAR-P10-03", str(ctx.exception))

        with self.assertRaises(ValidationError) as ctx2:
            DealGuidanceResponseDTO(
                status=DealGuidanceStatus.SUCCESS,
                stage_proposal={
                    "deal_id": 1,
                    "target_stage_id": 4,
                    "requires_dual_approval": True,  # FORBIDDEN
                },
            )
        self.assertIn("INVAR-P10-02/INVAR-P10-03", str(ctx2.exception))

    def test_16_deal_guidance_response_dto_invar_p10_04_financial_forbidden(self):
        """INVAR-P10-04: close_proposal cannot contain win_closing_date or payment received."""
        with self.assertRaises(ValidationError) as ctx:
            DealGuidanceResponseDTO(
                status=DealGuidanceStatus.SUCCESS,
                close_proposal={
                    "deal_id": 1,
                    "win_closing_date": "2026-10-06T12:00:00Z",  # FORBIDDEN
                },
            )
        self.assertIn("INVAR-P10-04", str(ctx.exception))

        with self.assertRaises(ValidationError) as ctx2:
            DealGuidanceResponseDTO(
                status=DealGuidanceStatus.SUCCESS,
                close_proposal={
                    "deal_id": 1,
                    "payment_received": True,  # FORBIDDEN
                },
            )
        self.assertIn("INVAR-P10-04", str(ctx2.exception))

    def test_17_deal_guidance_response_dto_status_normalization(self):
        """Verify status normalization and invalid status rejection."""
        resp = DealGuidanceResponseDTO(status="success")
        self.assertEqual(resp.status, DealGuidanceStatus.SUCCESS)

        with self.assertRaises(ValidationError) as ctx:
            DealGuidanceResponseDTO(status="UNKNOWN_STATUS")
        self.assertIn("Invalid status", str(ctx.exception))

    def test_18_deal_guidance_response_dto_citation_sync(self):
        """Verify automatic syncing between citations and grounded_citation_ids."""
        resp = DealGuidanceResponseDTO(
            status=DealGuidanceStatus.SUCCESS,
            citations=[{"citation_id": "c1", "safe_snippet": "info"}],
        )
        self.assertEqual(resp.grounded_citation_ids, ["c1"])


class TestWP2DealGuidanceNodeExecution(unittest.TestCase):
    """Execution unit tests for execute_deal_guidance_agent."""

    def setUp(self):
        self.mock_llm = MockLLMProvider(
            default_text="Đề xuất chuyển Deal #101 sang giai đoạn Đàm Phán [cite_deal_doc_1].",
            simulated_tokens=80,
        )
        self.citation1 = CitationDTO(
            citation_id="cite_deal_doc_1",
            source_model="crm.deal",
            source_id="101",
            source_revision="a" * 64,
            safe_snippet="Khách hàng đã ký thỏa thuận bảo mật và sẵn sàng nhận báo giá.",
            verified_at="2026-10-06T12:00:00Z",
        )
        self.citation2 = CitationDTO(
            citation_id="cite_deal_doc_2",
            source_model="crm.request",
            source_id="202",
            source_revision="b" * 64,
            safe_snippet="Thời hạn chốt hợp đồng dự kiến là cuối tháng này.",
            verified_at="2026-10-06T12:00:00Z",
        )

    def test_19_fail_closed_zero_citations_no_llm_call(self):
        """
        Fail-closed on Evidence Gap:
        When citations is empty, node returns status='NO_RELEVANT_KNOWLEDGE',
        confidence=0.0, tokens_consumed=0, and makes 0 calls to LLM.
        """
        spied_llm = MagicMock(spec=BaseLLMProvider)
        state: AgentGraphState = {
            "current_step": 0,
            "prompt": "Tư vấn hướng xử lý deal",
            "context": {"citations": []},
            "steps_history": [],
        }

        res = execute_deal_guidance_agent(state, spied_llm)

        spied_llm.generate.assert_not_called()
        self.assertEqual(res["total_tokens_used"], 0)
        self.assertEqual(res["confidence"], 0.0)
        self.assertEqual(res["deal_payload"]["status"], "NO_RELEVANT_KNOWLEDGE")
        self.assertIn("NO_RELEVANT_KNOWLEDGE", res["output_text"])
        self.assertEqual(len(res["proposals"]), 0)
        self.assertFalse(res["requires_human_approval"])

    def test_20_fail_closed_none_citations_no_llm_call(self):
        """When citations is None or missing, node fails closed with 0 LLM calls."""
        spied_llm = MagicMock(spec=BaseLLMProvider)
        state: AgentGraphState = {
            "current_step": 0,
            "prompt": "Tư vấn hướng xử lý deal",
            "context": {},
            "steps_history": [],
        }

        res = execute_deal_guidance_agent(state, spied_llm)

        spied_llm.generate.assert_not_called()
        self.assertEqual(res["total_tokens_used"], 0)
        self.assertEqual(res["deal_payload"]["status"], "NO_RELEVANT_KNOWLEDGE")

    def test_21_policy_conflict_detection_handoff_required(self):
        """When policy conflict flag is set, node halts and returns HANDOFF_REQUIRED with confidence=0.5."""
        spied_llm = MagicMock(spec=BaseLLMProvider)
        state: AgentGraphState = {
            "current_step": 0,
            "prompt": "Tư vấn hướng xử lý",
            "context": {
                "citations": [self.citation1],
                "has_policy_conflict": True,
                "handoff_reason": "Mâu thuẫn chính sách phê duyệt vượt quyền",
            },
            "steps_history": [],
        }

        res = execute_deal_guidance_agent(state, spied_llm)

        spied_llm.generate.assert_not_called()
        self.assertEqual(res["total_tokens_used"], 0)
        self.assertEqual(res["confidence"], 0.5)
        self.assertEqual(res["deal_payload"]["status"], "HANDOFF_REQUIRED")
        self.assertIn("HANDOFF_REQUIRED", res["output_text"])
        self.assertEqual(len(res["proposals"]), 0)

    def test_22_policy_conflict_entities_without_supersedes(self):
        """When two policy entities exist without a SUPERSEDES edge, node triggers handoff."""
        spied_llm = MagicMock(spec=BaseLLMProvider)
        state: AgentGraphState = {
            "current_step": 0,
            "prompt": "Tư vấn deal",
            "context": {
                "citations": [self.citation1],
                "policy_entities": ["POL-1", "POL-2"],
                "relations": [{"relation_type": "RELATES_TO"}],
            },
            "steps_history": [],
        }

        res = execute_deal_guidance_agent(state, spied_llm)

        spied_llm.generate.assert_not_called()
        self.assertEqual(res["deal_payload"]["status"], "HANDOFF_REQUIRED")
        self.assertEqual(res["confidence"], 0.5)

    def test_23_query_type_summary_execution(self):
        """Query type SUMMARY: produces grounded summary, zero proposals, requires_human_approval=False."""
        state: AgentGraphState = {
            "current_step": 0,
            "query_type": "SUMMARY",
            "prompt": "Tóm tắt tiến độ Deal #101",
            "context": {
                "citations": [self.citation1],
                "deal_context": {"id": 101, "name": "Enterprise Renewal"},
            },
            "steps_history": [],
        }

        res = execute_deal_guidance_agent(state, self.mock_llm)

        self.assertEqual(res["deal_payload"]["status"], "SUCCESS")
        self.assertIsNotNone(res["deal_payload"]["summary"])
        self.assertIsNone(res["deal_payload"]["stage_proposal"])
        self.assertIsNone(res["deal_payload"]["close_proposal"])
        self.assertEqual(len(res["proposals"]), 0)
        self.assertFalse(res["requires_human_approval"])

    def test_24_query_type_next_step_execution(self):
        """
        Query type NEXT_STEP: produces next_step_draft and DEAL_NEXT_STEP_DRAFT proposal.
        Proposal has estimated_risk='LOW' and requires_human_approval=False.
        """
        state: AgentGraphState = {
            "current_step": 0,
            "query_type": "NEXT_STEP",
            "prompt": "Gợi ý bước tiếp theo cho Deal #101",
            "context": {
                "citations": [self.citation1],
                "deal_context": {"id": 101, "name": "Enterprise Renewal"},
            },
            "steps_history": [],
        }

        res = execute_deal_guidance_agent(state, self.mock_llm)

        self.assertEqual(res["deal_payload"]["status"], "SUCCESS")
        self.assertIsNotNone(res["deal_payload"]["next_step_draft"])
        self.assertTrue(res["deal_payload"]["next_step_draft"]["is_draft"])

        self.assertEqual(len(res["proposals"]), 1)
        prop = res["proposals"][0]
        self.assertEqual(prop["action_key"], "deal.next_step_draft")
        self.assertEqual(prop["estimated_risk"], "LOW")
        self.assertFalse(res["requires_human_approval"])

    def test_25_query_type_stage_proposal_execution(self):
        """
        Query type STAGE_PROPOSAL: produces stage_proposal and 'crm.update_deal_stage' proposal.
        Proposal has estimated_risk='MEDIUM' and requires_human_approval=True (blocks for HITL).
        """
        state: AgentGraphState = {
            "current_step": 0,
            "query_type": "STAGE_PROPOSAL",
            "target_stage_id": 4,
            "prompt": "Đề xuất chuyển stage cho Deal #101",
            "context": {
                "citations": [self.citation1],
                "deal_context": {"id": 101, "target_stage_id": 4},
            },
            "steps_history": [],
        }

        res = execute_deal_guidance_agent(state, self.mock_llm)

        self.assertEqual(res["deal_payload"]["status"], "SUCCESS")
        stage_prop = res["deal_payload"]["stage_proposal"]
        self.assertIsNotNone(stage_prop)
        self.assertEqual(stage_prop["target_stage_id"], 4)
        self.assertTrue(stage_prop["is_draft"])

        self.assertEqual(len(res["proposals"]), 1)
        prop = res["proposals"][0]
        self.assertEqual(prop["action_key"], "crm.update_deal_stage")
        self.assertEqual(prop["estimated_risk"], "MEDIUM")
        self.assertTrue(res["requires_human_approval"])

    def test_26_query_type_close_proposal_execution(self):
        """
        Query type CLOSE_PROPOSAL: produces close_proposal and 'crm.close_deal' proposal.
        Proposal has estimated_risk='HIGH' and requires_human_approval=True (blocks for HITL).
        """
        state: AgentGraphState = {
            "current_step": 0,
            "query_type": "CLOSE_PROPOSAL",
            "close_reason": {"id": 9, "code": "COMPETITOR_WON"},
            "prompt": "Đề xuất đóng Deal #101 do đối thủ thắng",
            "context": {
                "citations": [self.citation1],
                "deal_context": {"id": 101},
            },
            "steps_history": [],
        }

        res = execute_deal_guidance_agent(state, self.mock_llm)

        self.assertEqual(res["deal_payload"]["status"], "SUCCESS")
        close_prop = res["deal_payload"]["close_proposal"]
        self.assertIsNotNone(close_prop)
        self.assertEqual(close_prop["closing_reason_id"], 9)
        self.assertTrue(close_prop["is_draft"])

        self.assertEqual(len(res["proposals"]), 1)
        prop = res["proposals"][0]
        self.assertEqual(prop["action_key"], "crm.close_deal")
        self.assertEqual(prop["estimated_risk"], "HIGH")
        self.assertTrue(res["requires_human_approval"])

    def test_27_invar_p10_02_p10_03_p10_04_proposals_have_no_forbidden_fields(self):
        """
        Enforce INVAR-P10-02, INVAR-P10-03, INVAR-P10-04 on generated proposal payloads:
        - NO stage_classification
        - NO requires_dual_approval
        - NO win_closing_date
        - NO payment creation
        """
        # Test stage proposal output
        state_stage: AgentGraphState = {
            "current_step": 0,
            "query_type": "STAGE_PROPOSAL",
            "target_stage_id": 3,
            "context": {"citations": [self.citation1], "deal_context": {"id": 101}},
            "steps_history": [],
        }
        res_stage = execute_deal_guidance_agent(state_stage, self.mock_llm)
        stage_payload = res_stage["proposals"][0]["sanitized_payload"]
        self.assertNotIn("stage_classification", stage_payload)
        self.assertNotIn("requires_dual_approval", stage_payload)
        self.assertNotIn("is_success_stage", stage_payload)

        # Test close proposal output
        state_close: AgentGraphState = {
            "current_step": 0,
            "query_type": "CLOSE_PROPOSAL",
            "close_reason": "WON_DEAL",
            "context": {"citations": [self.citation1], "deal_context": {"id": 101}},
            "steps_history": [],
        }
        res_close = execute_deal_guidance_agent(state_close, self.mock_llm)
        close_payload = res_close["proposals"][0]["sanitized_payload"]
        self.assertNotIn("win_closing_date", close_payload)
        self.assertNotIn("payment", close_payload)
        self.assertNotIn("payment_received", close_payload)

    def test_28_evidence_grounding_system_prompt_delimiters(self):
        """Verify prompt structural delimiters passed to LLM."""
        spied_llm = MagicMock(spec=BaseLLMProvider)
        spied_llm.generate.return_value = LLMResponse(
            content="Grounded response [cite_deal_doc_1]",
            usage=LLMUsage(prompt_tokens=50, completion_tokens=30, total_tokens=80),
        )

        state: AgentGraphState = {
            "current_step": 0,
            "query_type": "SUMMARY",
            "prompt": "Tóm tắt Deal 101",
            "context": {"citations": [self.citation1], "deal_context": {"id": 101}},
            "steps_history": [],
        }

        execute_deal_guidance_agent(state, spied_llm)

        spied_llm.generate.assert_called_once()
        call_prompt, call_kwargs = spied_llm.generate.call_args
        prompt_text = call_prompt[0]
        self.assertIn("<query_type>SUMMARY</query_type>", prompt_text)
        self.assertIn("<deal_id>101</deal_id>", prompt_text)
        self.assertIn("<verified_citations>", prompt_text)
        self.assertIn("[cite_deal_doc_1]: Khách hàng đã ký thỏa thuận bảo mật", prompt_text)

        sys_inst = call_kwargs.get("system_instruction", "")
        self.assertIn("DEAL GUIDANCE SPECIALIST", sys_inst)
        self.assertIn("STRICT INVARIANTS", sys_inst)

    def test_29_uncertainty_tier_calculation(self):
        """Verify uncertainty tier calculation based on assumptions and confidence."""
        state_low_conf: AgentGraphState = {
            "current_step": 0,
            "query_type": "SUMMARY",
            "context": {
                "citations": [
                    {
                        "citation_id": "c_low",
                        "safe_snippet": "Snippet",
                        "confidence_score": 0.6,
                    }
                ]
            },
            "steps_history": [],
        }

        res = execute_deal_guidance_agent(state_low_conf, self.mock_llm)
        self.assertEqual(res["uncertainty_tier"], UncertaintyTier.HIGH.value)

    def test_30_error_recovery_corrupt_or_missing_deal_id(self):
        """Verify graceful error recovery when deal_id is missing or malformed."""
        state_corrupt: AgentGraphState = {
            "current_step": 0,
            "deal_id": "invalid_not_an_int",
            "query_type": "SUMMARY",
            "context": {"citations": [self.citation1]},
            "steps_history": [],
        }

        res = execute_deal_guidance_agent(state_corrupt, self.mock_llm)
        self.assertEqual(res["deal_payload"]["status"], "SUCCESS")
        self.assertEqual(res["execution_state"], "COMPLETED")


class TestWP2DealGuidanceStateGraphIntegration(unittest.TestCase):
    """Integration tests verifying StateGraph routing and execution for deal guidance."""

    def setUp(self):
        self.provider = MockLLMProvider(
            default_text="Khuyến nghị xử lý deal [cite_deal_doc_1].",
            simulated_tokens=75,
        )
        self.citation1 = CitationDTO(
            citation_id="cite_deal_doc_1",
            source_model="crm.deal",
            source_id="101",
            source_revision="c" * 64,
            safe_snippet="Deal đang trong tiến trình đàm phán hợp đồng thương mại.",
            verified_at="2026-10-06T12:00:00Z",
        )

    def test_31_stategraph_route_decision_deal_guidance(self):
        """Verify route_decision deterministically routes SALES_DEAL_GUIDANCE to deal_guidance_agent."""
        self.assertEqual(
            route_decision({"agent_type": "SALES_DEAL_GUIDANCE"}),
            "deal_guidance_agent",
        )

    def test_32_make_agent_node_sales_deal_guidance(self):
        """Verify make_agent_node('SALES_DEAL_GUIDANCE') delegates to execute_deal_guidance_agent."""
        node_fn = make_agent_node("SALES_DEAL_GUIDANCE", self.provider)
        state: AgentGraphState = {
            "current_step": 0,
            "agent_type": "SALES_DEAL_GUIDANCE",
            "query_type": "SUMMARY",
            "prompt": "Tư vấn deal 101",
            "context": {"citations": [self.citation1]},
            "steps_history": [],
        }
        res = node_fn(state)
        self.assertIn("Khuyến nghị xử lý deal", res["output_text"])
        self.assertEqual(res["last_node"], "deal_guidance_agent")

    def test_33_stategraph_end_to_end_summary_completed(self):
        """
        Verify end-to-end execution of compiled StateGraph with SALES_DEAL_GUIDANCE & SUMMARY:
        START -> route -> deal_guidance_agent -> submit_proposal -> render_response -> END
        Because summary requires no human approval, it completes immediately.
        """
        graph = build_reasoning_graph(provider=self.provider)

        state: AgentGraphState = {
            "run_id": "test-run-deal-summary",
            "current_step": 0,
            "agent_type": "SALES_DEAL_GUIDANCE",
            "query_type": "SUMMARY",
            "prompt": "Tóm tắt tình hình deal",
            "context": {
                "citations": [self.citation1],
                "deal_context": {"id": 101},
            },
            "steps_history": [],
        }

        config = {"configurable": {"thread_id": state["run_id"]}}
        result = graph.invoke(state, config=config)

        self.assertEqual(result["execution_state"], "COMPLETED")
        self.assertIn("Khuyến nghị xử lý deal", result["output_text"])
        self.assertGreater(result["total_tokens_used"], 0)

        executed_nodes = [s["node_name"] for s in result["steps_history"]]
        self.assertIn("route", executed_nodes)
        self.assertIn("deal_guidance_agent", executed_nodes)
        self.assertIn("submit_proposal", executed_nodes)
        self.assertIn("render_response", executed_nodes)

    def test_34_stategraph_end_to_end_stage_proposal_transitions_to_waiting_human(self):
        """
        Verify end-to-end execution of STAGE_PROPOSAL transitions to WAITING_HUMAN:
        START -> route -> deal_guidance_agent -> submit_proposal -> wait_human -> render_response -> END
        """
        graph = build_reasoning_graph(provider=self.provider)

        state: AgentGraphState = {
            "run_id": "test-run-deal-stage-hitl",
            "current_step": 0,
            "agent_type": "SALES_DEAL_GUIDANCE",
            "query_type": "STAGE_PROPOSAL",
            "target_stage_id": 4,
            "prompt": "Đề xuất chuyển stage deal",
            "context": {
                "citations": [self.citation1],
                "deal_context": {"id": 101},
            },
            "steps_history": [],
        }

        config = {"configurable": {"thread_id": state["run_id"]}}
        result = graph.invoke(state, config=config)

        self.assertEqual(result["execution_state"], "WAITING_HUMAN")
        self.assertEqual(result["wait_reason"], "WAITING_HUMAN_APPROVAL")
        self.assertEqual(len(result["proposals"]), 1)
        self.assertEqual(result["proposals"][0]["action_key"], "crm.update_deal_stage")

    def test_35_stategraph_end_to_end_close_proposal_transitions_to_waiting_human(self):
        """Verify end-to-end execution of CLOSE_PROPOSAL transitions to WAITING_HUMAN."""
        graph = build_reasoning_graph(provider=self.provider)

        state: AgentGraphState = {
            "run_id": "test-run-deal-close-hitl",
            "current_step": 0,
            "agent_type": "SALES_DEAL_GUIDANCE",
            "query_type": "CLOSE_PROPOSAL",
            "close_reason": "LOST",
            "prompt": "Đề xuất đóng deal",
            "context": {
                "citations": [self.citation1],
                "deal_context": {"id": 101},
            },
            "steps_history": [],
        }

        config = {"configurable": {"thread_id": state["run_id"]}}
        result = graph.invoke(state, config=config)

        self.assertEqual(result["execution_state"], "WAITING_HUMAN")
        self.assertEqual(len(result["proposals"]), 1)
        self.assertEqual(result["proposals"][0]["action_key"], "crm.close_deal")

    def test_36_stategraph_end_to_end_fail_closed_zero_citations(self):
        """Verify end-to-end execution with empty citations completes with 0 tokens and NO_RELEVANT_KNOWLEDGE."""
        graph = build_reasoning_graph(provider=self.provider)

        state: AgentGraphState = {
            "run_id": "test-run-deal-fail-closed",
            "current_step": 0,
            "agent_type": "SALES_DEAL_GUIDANCE",
            "prompt": "Tư vấn deal khi không có tài liệu",
            "context": {"citations": []},
            "steps_history": [],
        }

        config = {"configurable": {"thread_id": state["run_id"]}}
        result = graph.invoke(state, config=config)

        self.assertEqual(result["execution_state"], "COMPLETED")
        self.assertIn("NO_RELEVANT_KNOWLEDGE", result["output_text"])
        self.assertEqual(result["total_tokens_used"], 0)
        self.assertEqual(len(result["proposals"]), 0)

    def test_37_invar_p04_01_ast_guard_zero_crm_db_access_in_sidecar(self):
        """
        INVAR-P04-01: AST scanning of deal_guidance.py and deal.py to prove ZERO Django,
        ZERO CRM, and ZERO database module imports exist.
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

        target_files = [
            Path(__file__).resolve().parent.parent.parent / "sidecar" / "schemas" / "deal.py",
            Path(__file__).resolve().parent.parent.parent / "sidecar" / "graph" / "nodes" / "deal_guidance.py",
        ]

        violations = []
        for py_file in target_files:
            self.assertTrue(py_file.exists(), f"File {py_file} does not exist!")
            content = py_file.read_text(encoding="utf-8")
            tree = ast.parse(content, filename=str(py_file))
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
            f"INVAR-P04-01 Violation detected in sidecar deal files:\n" + "\n".join(violations),
        )


if __name__ == "__main__":
    unittest.main()
