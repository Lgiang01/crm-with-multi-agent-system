"""
tests/phase09/test_wp2_sidecar_sales.py

Test Suite for Phase 09 WP2: Sidecar Node & Schemas Specialist.
Covers:
- UncertaintyTier, CompatibilityStatus enums
- ProductCompatibilityItemDTO, ProductFitDraftDTO, SalesGuidancePayloadDTO (Pydantic V2, extra='forbid', frozen=True)
- SidecarAgentType.SALES_GUIDANCE & SidecarActionType.SALES_PRODUCT_FIT_DRAFT enum registration
- Schema exports in sidecar.schemas
- Deterministic context_hash (compute_context_hash)
- INVAR-P09-03: Fail-closed when citations empty (0 token, 0 LLM call, confidence=0.0, uncertainty=UNKNOWN)
- Policy Conflict check -> HANDOFF_REQUIRED (confidence=0.5, no speculative LLM call)
- 100% Pre-authorized Evidence Grounding system prompt & structural delimiters (<user_query>, <verified_citations>)
- Product fit analysis -> 'sales.product_fit_draft' proposal (estimated_risk='LOW', requires_human_approval=False)
- StateGraph routing & end-to-end execution
- INVAR-P04-01: Zero DB access from sidecar (AST validation)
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
from sidecar.graph.nodes import make_agent_node
from sidecar.graph.nodes.sales_guidance import (
    SALES_GUIDANCE_SYSTEM_PROMPT,
    execute_sales_guidance_agent,
)
from sidecar.graph.state import AgentGraphState
from sidecar.providers.base import BaseLLMProvider, LLMResponse, LLMUsage
from sidecar.providers.mock import MockLLMProvider
from sidecar.schemas import (
    CitationDTO,
    CompatibilityStatus,
    ProductCompatibilityItemDTO,
    ProductFitDraftDTO,
    ProductFitItemDTO,
    SalesGuidancePayloadDTO,
    SidecarActionType,
    SidecarAgentType,
    UncertaintyTier,
    compute_context_hash,
)


class TestWP2SidecarSalesSchemas(unittest.TestCase):
    """Unit tests for Sidecar Sales Guidance schemas and DTO contracts."""

    def test_01_uncertainty_tier_enum_values(self):
        """Verify UncertaintyTier enum members and string representations."""
        self.assertEqual(UncertaintyTier.LOW.value, "LOW")
        self.assertEqual(UncertaintyTier.MEDIUM.value, "MEDIUM")
        self.assertEqual(UncertaintyTier.HIGH.value, "HIGH")
        self.assertEqual(UncertaintyTier.UNKNOWN.value, "UNKNOWN")
        self.assertEqual(len(UncertaintyTier), 4)

    def test_02_compatibility_status_enum_values(self):
        """Verify CompatibilityStatus enum members and string representations."""
        self.assertEqual(CompatibilityStatus.COMPATIBLE.value, "COMPATIBLE")
        self.assertEqual(CompatibilityStatus.PARTIAL.value, "PARTIAL")
        self.assertEqual(CompatibilityStatus.INCOMPATIBLE.value, "INCOMPATIBLE")
        self.assertEqual(CompatibilityStatus.UNKNOWN.value, "UNKNOWN")
        self.assertEqual(len(CompatibilityStatus), 4)

    def test_03_product_compatibility_item_dto_valid(self):
        """Verify valid instantiation of ProductCompatibilityItemDTO."""
        item = ProductCompatibilityItemDTO(
            product_id=10,
            product_name="CRM Enterprise Suite",
            compatibility=CompatibilityStatus.COMPATIBLE,
            fit_score=0.95,
            rationale="Meets all scalability requirements according to architecture guide.",
            citation_ids=["cite_doc_1", "cite_doc_2"],
            potential_risks=["Requires SSO integration"],
            governing_policies=["POL-2026-SEC"],
            key_assumptions=["Client infrastructure supports OAuth2"],
        )
        self.assertEqual(item.product_id, 10)
        self.assertEqual(item.product_name, "CRM Enterprise Suite")
        self.assertEqual(item.compatibility, CompatibilityStatus.COMPATIBLE)
        self.assertEqual(item.fit_score, 0.95)
        self.assertEqual(len(item.citation_ids), 2)
        # Check alias
        self.assertIs(ProductFitItemDTO, ProductCompatibilityItemDTO)

    def test_04_product_compatibility_item_dto_extra_forbid(self):
        """Verify extra fields are strictly forbidden on ProductCompatibilityItemDTO."""
        with self.assertRaises(ValidationError) as ctx:
            ProductCompatibilityItemDTO(
                product_id=10,
                product_name="CRM Enterprise Suite",
                unknown_field="forbidden_value",
            )
        self.assertIn("extra_forbidden", str(ctx.exception))

    def test_05_product_compatibility_item_dto_frozen(self):
        """Verify ProductCompatibilityItemDTO is immutable (frozen=True)."""
        item = ProductCompatibilityItemDTO(
            product_id=10,
            product_name="CRM Enterprise Suite",
        )
        with self.assertRaises(ValidationError):
            item.product_name = "Modified Name"

    def test_06_product_compatibility_item_dto_alias_normalization(self):
        """Verify normalization of aliases like fit_status and compatibility_score."""
        item = ProductCompatibilityItemDTO(
            product_id=5,
            product_name="Standard Cloud",
            fit_status="PARTIAL_FIT",
            compatibility_score=0.8,
            fit_reasons=["Partial fit for high-concurrency workloads"],
        )
        self.assertEqual(item.compatibility, CompatibilityStatus.PARTIAL)
        self.assertEqual(item.fit_score, 0.8)
        self.assertIn("Partial fit", item.rationale)

    def test_07_product_fit_draft_dto_valid(self):
        """Verify valid ProductFitDraftDTO instantiation with invariants."""
        item = ProductCompatibilityItemDTO(
            product_id=1,
            product_name="Starter Package",
            compatibility=CompatibilityStatus.COMPATIBLE,
            fit_score=1.0,
            rationale="Ideal for SMBs",
        )
        draft = ProductFitDraftDTO(
            deal_id=101,
            request_id=202,
            overall_status=CompatibilityStatus.COMPATIBLE,
            overall_score=0.98,
            recommended_items=[item],
            prerequisites_met=True,
            key_assumptions=["Standard hosting"],
        )
        self.assertEqual(draft.deal_id, 101)
        self.assertEqual(draft.request_id, 202)
        self.assertTrue(draft.is_draft)
        self.assertTrue(draft.requires_human_review)
        self.assertEqual(draft.draft_status, "DRAFT")
        self.assertEqual(len(draft.recommended_items), 1)

    def test_08_product_fit_draft_dto_extra_forbid(self):
        """Verify extra fields are strictly forbidden on ProductFitDraftDTO."""
        with self.assertRaises(ValidationError) as ctx:
            ProductFitDraftDTO(
                deal_id=1,
                overall_status=CompatibilityStatus.COMPATIBLE,
                unauthorized_attr="malicious_payload",
            )
        self.assertIn("extra_forbidden", str(ctx.exception))

    def test_09_product_fit_draft_dto_frozen(self):
        """Verify ProductFitDraftDTO is immutable (frozen=True)."""
        draft = ProductFitDraftDTO(
            deal_id=1,
            overall_status=CompatibilityStatus.COMPATIBLE,
        )
        with self.assertRaises(ValidationError):
            draft.overall_status = CompatibilityStatus.INCOMPATIBLE

    def test_10_product_fit_draft_dto_invariants_enforced(self):
        """Verify INVAR-P09-01: is_draft and requires_human_review cannot be False."""
        with self.assertRaises(ValidationError) as ctx:
            ProductFitDraftDTO(
                deal_id=1,
                overall_status=CompatibilityStatus.COMPATIBLE,
                is_draft=False,
            )
        self.assertIn("is_draft must always be True", str(ctx.exception))

        with self.assertRaises(ValidationError) as ctx2:
            ProductFitDraftDTO(
                deal_id=1,
                overall_status=CompatibilityStatus.COMPATIBLE,
                requires_human_review=False,
            )
        self.assertIn("requires_human_review must always be True", str(ctx2.exception))

    def test_11_sales_guidance_payload_dto_valid(self):
        """Verify valid instantiation of SalesGuidancePayloadDTO."""
        payload = SalesGuidancePayloadDTO(
            status="GROUNDED_ANSWER",
            answer="Bảo hành 24 tháng theo [cite_para_1].",
            citations=["cite_para_1"],
            uncertainty=UncertaintyTier.LOW,
            confidence=0.95,
            model_release="v1.0.0",
            context_hash="abc123hash",
            key_assumptions=["Standard terms apply"],
        )
        self.assertEqual(payload.status, "GROUNDED_ANSWER")
        self.assertEqual(payload.answer, "Bảo hành 24 tháng theo [cite_para_1].")
        self.assertEqual(payload.answer_text, "Bảo hành 24 tháng theo [cite_para_1].")
        self.assertEqual(payload.uncertainty, UncertaintyTier.LOW)
        self.assertEqual(payload.uncertainty_tier, UncertaintyTier.LOW)
        self.assertEqual(payload.grounded_citation_ids, ["cite_para_1"])
        self.assertEqual(payload.confidence, 0.95)

    def test_12_sales_guidance_payload_dto_extra_forbid(self):
        """Verify extra fields are forbidden on SalesGuidancePayloadDTO."""
        with self.assertRaises(ValidationError) as ctx:
            SalesGuidancePayloadDTO(
                status="GROUNDED_ANSWER",
                answer="Valid answer",
                unexpected_field="disallowed",
            )
        self.assertIn("extra_forbidden", str(ctx.exception))

    def test_13_sales_guidance_payload_dto_frozen(self):
        """Verify SalesGuidancePayloadDTO is immutable (frozen=True)."""
        payload = SalesGuidancePayloadDTO(
            status="GROUNDED_ANSWER",
            answer="Original answer",
        )
        with self.assertRaises(ValidationError):
            payload.answer = "Changed answer"

    def test_14_sales_guidance_payload_dto_alias_sync(self):
        """Verify bi-directional synchronization of answer/answer_text and uncertainty."""
        p1 = SalesGuidancePayloadDTO(
            answer_text="Answer via answer_text",
            uncertainty_tier=UncertaintyTier.HIGH,
        )
        self.assertEqual(p1.answer, "Answer via answer_text")
        self.assertEqual(p1.uncertainty, UncertaintyTier.HIGH)

        p2 = SalesGuidancePayloadDTO(
            answer="Answer via answer",
            uncertainty=UncertaintyTier.MEDIUM,
        )
        self.assertEqual(p2.answer_text, "Answer via answer")
        self.assertEqual(p2.uncertainty_tier, UncertaintyTier.MEDIUM)

    def test_15_enums_registration_in_sidecar(self):
        """Verify SALES_GUIDANCE and SALES_PRODUCT_FIT_DRAFT enums are registered."""
        self.assertEqual(SidecarAgentType.SALES_GUIDANCE.value, "SALES_GUIDANCE")
        self.assertEqual(SidecarActionType.SALES_PRODUCT_FIT_DRAFT.value, "sales.product_fit_draft")

    def test_16_schemas_package_exports(self):
        """Verify schemas package exports all required Phase 09 items."""
        from sidecar.schemas import (
            CompatibilityStatus,
            ProductCompatibilityItemDTO,
            ProductFitDraftDTO,
            ProductFitItemDTO,
            SalesGuidancePayloadDTO,
            UncertaintyTier,
            compute_context_hash,
        )
        self.assertIsNotNone(UncertaintyTier)
        self.assertIsNotNone(CompatibilityStatus)
        self.assertIsNotNone(ProductCompatibilityItemDTO)
        self.assertIsNotNone(ProductFitItemDTO)
        self.assertIsNotNone(ProductFitDraftDTO)
        self.assertIsNotNone(SalesGuidancePayloadDTO)
        self.assertTrue(callable(compute_context_hash))

    def test_17_deterministic_context_hash(self):
        """Verify compute_context_hash produces identical deterministic SHA-256."""
        dict1 = {"query": "Pricing SLA", "deal_id": 42, "role": "sales"}
        dict2 = {"role": "sales", "deal_id": 42, "query": "Pricing SLA"}
        h1 = compute_context_hash(dict1)
        h2 = compute_context_hash(dict2)
        self.assertEqual(h1, h2)
        self.assertEqual(len(h1), 64)

        # Different content produces different hash
        h3 = compute_context_hash({"query": "Different query"})
        self.assertNotEqual(h1, h3)


class TestWP2SalesGuidanceNodeExecution(unittest.TestCase):
    """Unit tests for execute_sales_guidance_agent LangGraph node."""

    def setUp(self):
        self.mock_llm = MagicMock(spec=BaseLLMProvider)
        self.mock_llm.generate.return_value = LLMResponse(
            content="Giá gói Doanh Nghiệp là 10.000.000 VNĐ [cite_para_1].",
            usage=LLMUsage(prompt_tokens=80, completion_tokens=30, total_tokens=110),
        )
        self.citation1 = CitationDTO(
            citation_id="cite_para_1",
            source_model="help.paragraph",
            source_id="101",
            source_revision="a" * 64,
            safe_snippet="Gói Doanh Nghiệp có giá 10.000.000 VNĐ/năm.",
            verified_at="2026-10-06T12:00:00Z",
        )

    def test_18_fail_closed_zero_citations_no_llm_call(self):
        """
        INVAR-P09-03: When citations is empty list, node must fail closed immediately:
        - status='NO_RELEVANT_KNOWLEDGE'
        - confidence=0.0
        - uncertainty='UNKNOWN'
        - 0 tokens consumed
        - ZERO LLM calls made (circuit break)
        """
        state: AgentGraphState = {
            "current_step": 0,
            "prompt": "Giá gói dịch vụ là bao nhiêu?",
            "context": {"citations": []},
            "tools_invoked_count": 0,
            "total_tokens_used": 0,
            "steps_history": [],
        }

        res = execute_sales_guidance_agent(state, self.mock_llm)

        # Invariant checks
        self.mock_llm.generate.assert_not_called()
        self.assertEqual(res["total_tokens_used"], 0)
        self.assertIn("NO_RELEVANT_KNOWLEDGE", res["output_text"])
        self.assertEqual(res["confidence"], 0.0)
        self.assertEqual(res["uncertainty_tier"], "UNKNOWN")
        self.assertEqual(res["proposals"], [])
        self.assertFalse(res["requires_human_approval"])
        self.assertEqual(res["execution_state"], "COMPLETED")

        # Payload validation
        payload = res["sales_payload"]
        self.assertEqual(payload["status"], "NO_RELEVANT_KNOWLEDGE")
        self.assertEqual(payload["confidence"], 0.0)

    def test_19_fail_closed_none_citations_no_llm_call(self):
        """Verify fail-closed behavior when citations key is absent or None."""
        state: AgentGraphState = {
            "current_step": 0,
            "prompt": "Chính sách chiết khấu?",
            "context": {},
            "steps_history": [],
        }

        res = execute_sales_guidance_agent(state, self.mock_llm)

        self.mock_llm.generate.assert_not_called()
        self.assertIn("NO_RELEVANT_KNOWLEDGE", res["output_text"])
        self.assertEqual(res["confidence"], 0.0)
        self.assertEqual(res["uncertainty_tier"], "UNKNOWN")

    def test_20_policy_conflict_detection_handoff_required(self):
        """
        INVAR-P09-03: When policy conflict detected in context, node must return
        HANDOFF_REQUIRED with confidence=0.5 and skip speculative LLM answering.
        """
        state: AgentGraphState = {
            "current_step": 0,
            "prompt": "Áp dụng chính sách bảo hành nào?",
            "context": {
                "citations": [self.citation1],
                "has_policy_conflict": True,
                "handoff_reason": "Chính sách bảo hành 2024 và 2026 mâu thuẫn điều khoản đổi trả.",
            },
            "steps_history": [],
        }

        res = execute_sales_guidance_agent(state, self.mock_llm)

        self.mock_llm.generate.assert_not_called()
        self.assertIn("HANDOFF_REQUIRED", res["output_text"])
        self.assertEqual(res["confidence"], 0.5)
        self.assertEqual(res["uncertainty_tier"], "UNKNOWN")
        payload = res["sales_payload"]
        self.assertEqual(payload["status"], "HANDOFF_REQUIRED")
        self.assertIn("Chính sách bảo hành", payload["handoff_reason"])

    def test_21_policy_conflict_entities_without_supersedes(self):
        """Verify automatic detection of 2+ policy entities without SUPERSEDES relation."""
        state: AgentGraphState = {
            "current_step": 0,
            "prompt": "Quy định bảo hành?",
            "context": {
                "citations": [self.citation1],
                "policy_entities": [{"id": 1, "name": "Policy A"}, {"id": 2, "name": "Policy B"}],
                "relations": [{"relation_type": "RELATES_TO"}],
            },
            "steps_history": [],
        }

        res = execute_sales_guidance_agent(state, self.mock_llm)

        self.mock_llm.generate.assert_not_called()
        self.assertIn("HANDOFF_REQUIRED", res["output_text"])
        self.assertEqual(res["confidence"], 0.5)

    def test_22_grounded_answer_with_valid_citations(self):
        """
        Verify successful grounded answer generation when valid citations exist:
        - LLM is called with evidence
        - Tokens tracked
        - Response text grounded
        - status='GROUNDED_ANSWER'
        """
        state: AgentGraphState = {
            "current_step": 0,
            "prompt": "Giá gói Doanh Nghiệp?",
            "context": {
                "citations": [self.citation1],
            },
            "steps_history": [],
        }

        res = execute_sales_guidance_agent(state, self.mock_llm)

        self.mock_llm.generate.assert_called_once()
        self.assertIn("10.000.000 VNĐ", res["output_text"])
        self.assertEqual(res["citation_ids"], ["cite_para_1"])
        self.assertEqual(res["total_tokens_used"], 110)
        self.assertEqual(res["execution_state"], "COMPLETED")
        self.assertEqual(res["sales_payload"]["status"], "GROUNDED_ANSWER")

    def test_23_evidence_grounding_system_prompt_enforcement(self):
        """
        Verify system prompt and XML delimiters:
        - <user_query> and <verified_citations> wrapping
        - SALES_GUIDANCE_SYSTEM_PROMPT enforcement
        """
        state: AgentGraphState = {
            "current_step": 0,
            "prompt": "Hạn mức thanh toán là bao nhiêu?",
            "context": {
                "citations": [self.citation1],
            },
            "steps_history": [],
        }

        execute_sales_guidance_agent(state, self.mock_llm)

        call_args = self.mock_llm.generate.call_args
        prompt_arg = call_args[0][0]
        kwargs = call_args[1]

        self.assertIn("<user_query>", prompt_arg)
        self.assertIn("Hạn mức thanh toán là bao nhiêu?", prompt_arg)
        self.assertIn("</user_query>", prompt_arg)
        self.assertIn("<verified_citations>", prompt_arg)
        self.assertIn("[cite_para_1]: Gói Doanh Nghiệp có giá", prompt_arg)
        self.assertIn("</verified_citations>", prompt_arg)

        # System prompt integrity
        sys_inst = kwargs["system_instruction"]
        self.assertIn("STRICT INVARIANTS", sys_inst)
        self.assertIn("FAIL-CLOSED", sys_inst)
        self.assertIn("NO_RELEVANT_KNOWLEDGE", sys_inst)

    def test_24_product_fit_analysis_generates_read_only_proposal(self):
        """
        INVAR-P09-01: When deal_context is provided, node generates a read-only
        'sales.product_fit_draft' proposal with estimated_risk='LOW' and
        requires_human_approval=False (does not block HITL).
        """
        state: AgentGraphState = {
            "current_step": 0,
            "prompt": "Phân tích sản phẩm phù hợp cho Deal này",
            "context": {
                "citations": [self.citation1],
                "deal_context": {
                    "id": 88,
                    "name": "Bảo Hiểm Doanh Nghiệp",
                    "products": [{"id": 12, "name": "Gói Tích Hợp Pro"}],
                },
            },
            "steps_history": [],
        }

        res = execute_sales_guidance_agent(state, self.mock_llm)

        self.assertEqual(len(res["proposals"]), 1)
        prop = res["proposals"][0]
        self.assertEqual(prop["action_key"], "sales.product_fit_draft")
        self.assertEqual(prop["estimated_risk"], "LOW")
        self.assertFalse(res["requires_human_approval"])

        # Check payload of proposal
        draft_payload = prop["sanitized_payload"]
        self.assertEqual(draft_payload["deal_id"], 88)
        self.assertTrue(draft_payload["is_draft"])
        self.assertTrue(draft_payload["requires_human_review"])
        self.assertEqual(len(draft_payload["recommended_items"]), 1)
        self.assertEqual(draft_payload["recommended_items"][0]["product_id"], 12)

    def test_25_product_fit_read_only_draft_does_not_block_hitl(self):
        """
        Verify proposal_decision routing for read-only Product Fit Draft:
        Because requires_human_approval=False, it routes to 'render_response'
        instead of 'wait_human'.
        """
        state_with_draft: AgentGraphState = {
            "execution_state": "COMPLETED",
            "requires_human_approval": False,
            "proposals": [
                {
                    "action_key": "sales.product_fit_draft",
                    "estimated_risk": "LOW",
                }
            ],
        }
        decision = proposal_decision(state_with_draft)
        self.assertEqual(decision, "render_response")


class TestWP2StateGraphIntegration(unittest.TestCase):
    """Integration tests verifying StateGraph routing and execution for sales guidance."""

    def setUp(self):
        self.provider = MockLLMProvider(
            default_text="Gói giải pháp phù hợp [cite_para_1].",
            simulated_tokens=95,
        )
        self.citation1 = CitationDTO(
            citation_id="cite_para_1",
            source_model="help.paragraph",
            source_id="101",
            source_revision="b" * 64,
            safe_snippet="Giải pháp CRM tương thích chuẩn OpenAPI 3.0.",
            verified_at="2026-10-06T12:00:00Z",
        )

    def test_26_stategraph_route_decision_sales_guidance(self):
        """Verify route_decision deterministically routes SALES_GUIDANCE to sales_agent."""
        self.assertEqual(
            route_decision({"agent_type": "SALES_GUIDANCE"}),
            "sales_agent",
        )

    def test_27_make_agent_node_sales_guidance(self):
        """Verify make_agent_node('SALES_GUIDANCE') delegates to execute_sales_guidance_agent."""
        node_fn = make_agent_node("SALES_GUIDANCE", self.provider)
        state: AgentGraphState = {
            "current_step": 0,
            "agent_type": "SALES_GUIDANCE",
            "prompt": "Tư vấn gói giải pháp",
            "context": {"citations": [self.citation1]},
            "steps_history": [],
        }
        res = node_fn(state)
        self.assertIn("Gói giải pháp phù hợp", res["output_text"])
        self.assertEqual(res["last_node"], "sales_guidance_agent")

    def test_28_stategraph_end_to_end_sales_guidance_success(self):
        """
        Verify end-to-end execution of compiled StateGraph with SALES_GUIDANCE:
        START -> route -> sales_agent -> submit_proposal -> render_response -> END
        """
        graph = build_reasoning_graph(provider=self.provider)
        state: AgentGraphState = {
            "run_id": "test-sales-run-1",
            "agent_type": "SALES_GUIDANCE",
            "prompt": "Tư vấn tương thích gói giải pháp",
            "context": {
                "citations": [self.citation1],
                "deal_context": {"id": 99, "name": "Deal VIP"},
            },
            "budget_max_steps": 10,
            "budget_tool_limit": 5,
            "budget_token_ceiling": 15000,
            "current_step": 0,
            "tools_invoked_count": 0,
            "total_tokens_used": 0,
            "proposals": [],
            "steps_history": [],
        }

        config = {"configurable": {"thread_id": state["run_id"]}}
        result = graph.invoke(state, config=config)

        self.assertEqual(result["execution_state"], "COMPLETED")
        self.assertFalse(result.get("requires_human_approval", False))
        self.assertEqual(len(result["proposals"]), 1)
        self.assertEqual(result["proposals"][0]["action_key"], "sales.product_fit_draft")

    def test_29_stategraph_end_to_end_fail_closed_execution(self):
        """
        Verify StateGraph fail-closed flow when citations are empty:
        Outputs NO_RELEVANT_KNOWLEDGE with COMPLETED state and 0 tokens.
        """
        graph = build_reasoning_graph(provider=self.provider)
        state: AgentGraphState = {
            "run_id": "test-sales-failclosed-1",
            "agent_type": "SALES_GUIDANCE",
            "prompt": "Hỏi câu hỏi không có tài liệu",
            "context": {"citations": []},
            "budget_max_steps": 10,
            "budget_tool_limit": 5,
            "budget_token_ceiling": 15000,
            "current_step": 0,
            "tools_invoked_count": 0,
            "total_tokens_used": 0,
            "proposals": [],
            "steps_history": [],
        }

        config = {"configurable": {"thread_id": state["run_id"]}}
        result = graph.invoke(state, config=config)

        self.assertEqual(result["execution_state"], "COMPLETED")
        self.assertIn("NO_RELEVANT_KNOWLEDGE", result["output_text"])
        self.assertEqual(result["total_tokens_used"], 0)
        self.assertEqual(len(result["proposals"]), 0)

    def test_30_invar_p04_01_ast_guard_zero_crm_db_access_in_sidecar(self):
        """
        INVAR-P04-01: AST scanning of all files in sidecar/ to prove ZERO Django,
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

        sidecar_dir = Path(__file__).resolve().parent.parent.parent / "sidecar"
        py_files = list(sidecar_dir.rglob("*.py"))
        self.assertGreater(len(py_files), 5)

        violations = []
        for py_file in py_files:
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
            f"INVAR-P04-01 Violation detected in sidecar:\n" + "\n".join(violations),
        )


if __name__ == "__main__":
    unittest.main()
