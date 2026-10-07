"""
sidecar/graph/nodes/deal_guidance.py

Phase 10 WP2: Deal Guidance Agent Node for AI Reasoning Sidecar.
Enforces:
- INVAR-P04-01: Zero DB access from sidecar (100% in-memory reasoning, no Django ORM).
- INVAR-P10-01: Every output is untrusted observation/draft (is_draft=True).
- INVAR-P10-02: Sidecar cannot classify stage_classification (reserved for server-side authoritative lookup).
- INVAR-P10-03: Sidecar cannot decide requires_dual_approval (reserved for server policy engine).
- INVAR-P10-04: Sidecar cannot infer win_closing_date or payment received.
- Fail-Closed No-Answer: Empty citations -> status=NO_RELEVANT_KNOWLEDGE, confidence=0.0, 0 tokens.
- Policy Conflict Detection: Unresolved conflict -> status=HANDOFF_REQUIRED, confidence=0.5.
- Handles 4 query types: SUMMARY, NEXT_STEP, STAGE_PROPOSAL, CLOSE_PROPOSAL.
"""

import time
import uuid
from typing import Any, Dict, List, Optional, Union

from sidecar.graph.state import AgentGraphState
from sidecar.providers.base import BaseLLMProvider
from sidecar.providers.mock import MockLLMProvider
from sidecar.schemas.citation import CitationDTO
from sidecar.schemas.enums import SidecarActionType
from sidecar.schemas.sales import UncertaintyTier, compute_context_hash
from sidecar.schemas.deal import (
    DealCloseProposalDTO,
    DealGuidanceResponseDTO,
    DealGuidanceStatus,
    DealNextStepDraftDTO,
    DealQueryType,
    DealStageProposalDTO,
)

DEAL_GUIDANCE_SYSTEM_PROMPT = """BẠN LÀ DEAL GUIDANCE SPECIALIST CHO HỆ THỐNG CRM DOANH NGHIỆP.
NHIỆM VỤ CỦA BẠN LÀ PHÂN TÍCH, TÓM TẮT VÀ ĐƯA RA CÁC ĐỀ XUẤT HƯỚNG DẪN XỬ LÝ DEAL DỰA TRÊN DỮ LIỆU ĐƯỢC CUNG CẤP VÀ CÁC TRÍCH DẪN (CITATIONS) ĐÃ ĐƯỢC KIỂM CHỨNG.

CÁC NGUYÊN TẮC BẤT BIẾN NGHIÊM NGẶT (STRICT INVARIANTS):
1. CHỈ SỬ DỤNG BẰNG CHỨNG ĐÃ ĐƯỢC CUNG CẤP:
   - Mọi phân tích, đánh giá, đề xuất hành động BẮT BUỘC phải dựa trên trích dẫn có thực trong <verified_citations> và kèm mã [citation_id].
   - TUYỆT ĐỐI CẤM suy đoán hoặc bịa đặt thông tin không có trong tài liệu.
2. NGUYÊN TẮC QUAN SÁT/BẢN NHÁP (UNTRUSTED DRAFT - INVAR-P10-01):
   - Mọi đề xuất (bước tiếp theo, chuyển stage, đóng deal) chỉ là gợi ý mang tính tham khảo (observation/draft), KHÔNG tự động áp dụng vào CRM.
3. KHÔNG TỰ PHÂN LOẠI GIAI ĐOẠN (INVAR-P10-02 & INVAR-P10-03):
   - Tuyệt đối KHÔNG tự gán nhãn stage_classification (SUCCESS_STAGE, CONDITIONAL_SUCCESS_STAGE, ORDINARY_STAGE).
   - Tuyệt đối KHÔNG tự quyết định requires_dual_approval hay vượt quyền phê duyệt. Việc phân loại và duyệt thuộc quyền thẩm định của Django Server.
4. ĐỘC LẬP TÀI CHÍNH & KHÔNG TỰ SUY DIỄN THẮNG/THANH TOÁN (INVAR-P10-04):
   - Đóng deal hoặc chuyển stage KHÔNG BAO GIỜ tự suy diễn win_closing_date hay payment received.
   - Không tự ý tạo hoặc xác nhận thanh toán tài chính.
5. QUY TẮC ĐÓNG CỬA AN TOÀN (FAIL-CLOSED):
   - Nếu không có trích dẫn hoặc bằng chứng không liên quan: status = "NO_RELEVANT_KNOWLEDGE", confidence = 0.0.
   - Nếu phát hiện chính sách mâu thuẫn: status = "HANDOFF_REQUIRED", confidence = 0.5.
"""


def _check_policy_conflict(context: Dict[str, Any], state: AgentGraphState) -> bool:
    """
    Checks if there is an unresolved policy conflict in the context.
    INVAR-P09-03: Two or more policies without SUPERSEDES edge require handoff.
    """
    if context.get("has_policy_conflict") or state.get("has_policy_conflict"):
        return True
    if context.get("policy_conflict"):
        return True

    sanitized_attrs = context.get("sanitized_attributes", {}) if isinstance(context, dict) else {}
    if sanitized_attrs.get("has_policy_conflict"):
        return True

    policy_entities = context.get("policy_entities", [])
    relations = context.get("relations", [])
    if len(policy_entities) >= 2:
        has_supersedes = any(
            (r.get("relation_type") == "SUPERSEDES" or getattr(r, "relation_type", None) == "SUPERSEDES")
            for r in relations
            if isinstance(r, dict) or hasattr(r, "relation_type")
        )
        if not has_supersedes:
            return True

    return False


def _resolve_query_type(
    state: AgentGraphState,
    context: Dict[str, Any],
    deal_context: Dict[str, Any],
    prompt: str,
) -> DealQueryType:
    """
    Resolves the target query type from explicit state/context or falls back to prompt heuristics.
    """
    raw_query = (
        state.get("query_type")
        or context.get("query_type")
        or deal_context.get("query_type")
    )
    if raw_query:
        norm = str(raw_query).strip().upper()
        for qt in DealQueryType:
            if qt.value == norm:
                return qt

    p_lower = prompt.lower()
    if any(k in p_lower for k in ["đóng deal", "close deal", "lost deal", "won deal", "thất bại", "chốt deal", "close_proposal"]):
        return DealQueryType.CLOSE_PROPOSAL
    if any(k in p_lower for k in ["chuyển stage", "giai đoạn", "tiến độ", "stage proposal", "target stage", "stage_proposal"]):
        return DealQueryType.STAGE_PROPOSAL
    if any(k in p_lower for k in ["bước tiếp theo", "next step", "hành động tiếp theo", "next_step", "follow up"]):
        return DealQueryType.NEXT_STEP
    return DealQueryType.SUMMARY


def execute_deal_guidance_agent(
    state: AgentGraphState,
    llm: BaseLLMProvider,
) -> Dict[str, Any]:
    """
    Executes the Deal Guidance Agent node.
    Enforces:
    a) INVAR-P04-01: Zero DB access from sidecar (100% in-memory reasoning).
    b) Fail-Closed on Evidence Gap: 0 tokens, 0 LLM calls, confidence=0.0 when citations are empty.
    c) Policy conflict check -> HANDOFF_REQUIRED, confidence=0.5.
    d) System prompt: 100% Evidence Grounding with explicit [citation_id].
    e) 4 Query Types:
       - SUMMARY: Grounded summary of deal status & interactions.
       - NEXT_STEP: Generates DealNextStepDraftDTO & 'deal.next_step_draft' proposal.
       - STAGE_PROPOSAL: Generates DealStageProposalDTO & 'crm.update_deal_stage' proposal (requires_human=True).
         Strictly enforces INVAR-P10-02 (no stage_classification) and INVAR-P10-03 (no requires_dual_approval).
       - CLOSE_PROPOSAL: Generates DealCloseProposalDTO & 'crm.close_deal' proposal (requires_human=True).
         Strictly enforces INVAR-P10-04 (no win_closing_date, no payment creation).
    f) INVAR-P10-01: Every proposal and payload has is_draft=True.
    """
    start_time = time.perf_counter()
    current_step = state.get("current_step", 0)

    prompt = state.get("prompt", "")
    context = state.get("context", {}) or {}
    sanitized_attrs = context.get("sanitized_attributes", {}) if isinstance(context, dict) else {}
    deal_context = (
        state.get("deal_context")
        or context.get("deal_context")
        or context.get("deal")
        or sanitized_attrs.get("deal")
        or {}
    )

    # Extract citations
    raw_citations = (
        context.get("citations")
        or context.get("verified_citations")
        or sanitized_attrs.get("citations")
        or state.get("citations")
        or deal_context.get("citations")
        or []
    )

    context_hash = state.get("context_hash") or compute_context_hash(context)
    model_release = state.get("model_release", "v1.0.0")

    # Resolve Deal ID
    deal_id_val = (
        state.get("deal_id")
        or context.get("deal_id")
        or deal_context.get("id")
        or deal_context.get("deal_id")
        or sanitized_attrs.get("deal_id")
        or sanitized_attrs.get("id")
        or 1
    )
    try:
        deal_id = int(deal_id_val)
    except (ValueError, TypeError):
        deal_id = 1

    query_type = _resolve_query_type(state, context, deal_context, prompt)

    # -------------------------------------------------------------------------
    # a) Fail-Closed on Evidence Gap (0 token, 0 LLM call, confidence=0.0)
    # -------------------------------------------------------------------------
    if not raw_citations:
        duration_ms = (time.perf_counter() - start_time) * 1000
        steps_history = list(state.get("steps_history", []))
        steps_history.append({
            "step_index": current_step,
            "node_name": "deal_guidance_agent",
            "tokens_consumed": 0,
            "duration_ms": duration_ms,
            "citation_ids": [],
        })

        payload = DealGuidanceResponseDTO(
            status=DealGuidanceStatus.NO_RELEVANT_KNOWLEDGE,
            summary="NO_RELEVANT_KNOWLEDGE: Không tìm thấy căn cứ tri thức được kiểm chứng trong hệ thống để đưa ra hướng dẫn deal này.",
            next_step_draft=None,
            stage_proposal=None,
            close_proposal=None,
            confidence=0.0,
            uncertainty_tier=UncertaintyTier.UNKNOWN,
            key_assumptions=[],
            citations=[],
            grounded_citation_ids=[],
            is_draft=True,
            model_release=model_release,
            context_hash=context_hash,
        )

        return {
            "current_step": current_step + 1,
            "tools_invoked_count": state.get("tools_invoked_count", 0),
            "total_tokens_used": state.get("total_tokens_used", 0),
            "output_text": payload.summary,
            "deal_payload": payload.model_dump(),
            "proposals": [],
            "requires_human": False,
            "requires_human_approval": False,
            "execution_state": "COMPLETED",
            "steps_history": steps_history,
            "last_node": "deal_guidance_agent",
            "citation_ids": [],
            "uncertainty_tier": UncertaintyTier.UNKNOWN.value,
            "confidence": 0.0,
        }

    # -------------------------------------------------------------------------
    # b) Policy Conflict Check -> Early Handoff (HANDOFF_REQUIRED, confidence=0.5)
    # -------------------------------------------------------------------------
    if _check_policy_conflict(context, state):
        duration_ms = (time.perf_counter() - start_time) * 1000
        steps_history = list(state.get("steps_history", []))
        steps_history.append({
            "step_index": current_step,
            "node_name": "deal_guidance_agent",
            "tokens_consumed": 0,
            "duration_ms": duration_ms,
            "citation_ids": [],
        })

        handoff_reason = context.get(
            "handoff_reason",
            "Mâu thuẫn chính sách cần chuyên viên xử lý (POLICY_CONFLICT)",
        )

        citation_ids = [
            c.citation_id if hasattr(c, "citation_id") else (c.get("citation_id") if isinstance(c, dict) else str(c))
            for c in raw_citations
        ]

        payload = DealGuidanceResponseDTO(
            status=DealGuidanceStatus.HANDOFF_REQUIRED,
            summary=f"HANDOFF_REQUIRED: {handoff_reason}",
            next_step_draft=None,
            stage_proposal=None,
            close_proposal=None,
            confidence=0.5,
            uncertainty_tier=UncertaintyTier.UNKNOWN,
            key_assumptions=["Phát hiện chính sách mâu thuẫn chưa có quan hệ SUPERSEDES giải quyết xung đột."],
            citations=raw_citations,
            grounded_citation_ids=citation_ids,
            is_draft=True,
            handoff_reason=handoff_reason,
            model_release=model_release,
            context_hash=context_hash,
        )

        return {
            "current_step": current_step + 1,
            "tools_invoked_count": state.get("tools_invoked_count", 0),
            "total_tokens_used": state.get("total_tokens_used", 0),
            "output_text": payload.summary,
            "deal_payload": payload.model_dump(),
            "proposals": [],
            "requires_human": False,
            "requires_human_approval": False,
            "execution_state": "COMPLETED",
            "steps_history": steps_history,
            "last_node": "deal_guidance_agent",
            "citation_ids": citation_ids,
            "uncertainty_tier": UncertaintyTier.UNKNOWN.value,
            "confidence": 0.5,
        }

    # -------------------------------------------------------------------------
    # c) Pre-authorized Evidence Grounding & LLM Generation
    # -------------------------------------------------------------------------
    citation_ids: List[str] = []
    citation_blocks: List[str] = []
    min_confidence = 1.0

    for i, c in enumerate(raw_citations):
        cid = (
            getattr(c, "citation_id", None)
            or (c.get("citation_id") if isinstance(c, dict) else f"cite_{i}")
        )
        snip = (
            getattr(c, "safe_snippet", None)
            or (c.get("safe_snippet") if isinstance(c, dict) else str(c))
        )
        conf = (
            getattr(c, "confidence_score", 1.0)
            if hasattr(c, "confidence_score")
            else (c.get("confidence_score", 1.0) if isinstance(c, dict) else 1.0)
        )
        citation_ids.append(str(cid))
        citation_blocks.append(f"[{cid}]: {snip}")
        if conf < min_confidence:
            min_confidence = conf

    citations_formatted = "\n\n".join(citation_blocks)

    user_query_content = (
        f"<query_type>{query_type.value}</query_type>\n"
        f"<deal_id>{deal_id}</deal_id>\n"
        f"<deal_context>\n{deal_context}\n</deal_context>\n\n"
        f"<user_query>\n{prompt or f'Phân tích Deal #{deal_id} theo loại yêu cầu {query_type.value}'}\n</user_query>\n\n"
        f"<verified_citations>\n{citations_formatted}\n</verified_citations>"
    )

    resp = llm.generate(user_query_content, system_instruction=DEAL_GUIDANCE_SYSTEM_PROMPT)
    tokens_consumed = getattr(getattr(resp, "usage", None), "total_tokens", 150)
    answer_text = resp.content

    used_citation_ids = [cid for cid in citation_ids if cid in answer_text]
    if not used_citation_ids:
        used_citation_ids = list(citation_ids)

    key_assumptions: List[str] = list(context.get("key_assumptions", []))
    if not key_assumptions and ("giả định" in answer_text.lower() or "assumption" in answer_text.lower()):
        key_assumptions.append("Căn cứ trên các thông số kỹ thuật và thỏa thuận tiêu chuẩn trong deal.")

    # Uncertainty tier classification
    uncertainty = UncertaintyTier.LOW
    if context.get("uncertainty_tier"):
        try:
            uncertainty = UncertaintyTier(context["uncertainty_tier"])
        except ValueError:
            uncertainty = UncertaintyTier.LOW
    elif len(key_assumptions) > 2 or min_confidence < 0.7:
        uncertainty = UncertaintyTier.HIGH
    elif len(key_assumptions) > 0 or min_confidence < 0.9:
        uncertainty = UncertaintyTier.MEDIUM

    # -------------------------------------------------------------------------
    # d) Query Type Branching & Proposal Formulation
    # -------------------------------------------------------------------------
    proposals = list(state.get("proposals", []))
    requires_human = False

    next_step_draft: Optional[DealNextStepDraftDTO] = None
    stage_proposal: Optional[DealStageProposalDTO] = None
    close_proposal: Optional[DealCloseProposalDTO] = None

    if query_type == DealQueryType.SUMMARY:
        # Pure grounded summary
        pass

    elif query_type == DealQueryType.NEXT_STEP:
        action_text = answer_text[:250].strip() if len(answer_text) > 250 else answer_text.strip()
        target_date = str(deal_context.get("expected_closing_date") or "") or None

        next_step_draft = DealNextStepDraftDTO(
            deal_id=deal_id,
            recommended_action=action_text or "Theo dõi và liên hệ lại khách hàng theo tiến độ thỏa thuận.",
            target_date=target_date,
            rationale=answer_text,
            citation_ids=used_citation_ids,
            is_draft=True,
        )

        proposals.append({
            "proposal_id": str(uuid.uuid4()),
            "action_key": SidecarActionType.DEAL_NEXT_STEP_DRAFT.value,
            "sanitized_payload": next_step_draft.model_dump(),
            "evidence_ids": used_citation_ids,
            "estimated_risk": "LOW",
        })
        requires_human = False

    elif query_type == DealQueryType.STAGE_PROPOSAL:
        target_stage_val = (
            state.get("target_stage_id")
            or context.get("target_stage_id")
            or deal_context.get("target_stage_id")
            or 2
        )
        try:
            target_stage_id = int(target_stage_val)
        except (ValueError, TypeError):
            target_stage_id = 2

        # INVAR-P10-02 & INVAR-P10-03:
        # Strictly NO stage_classification and NO requires_dual_approval in proposal
        stage_proposal = DealStageProposalDTO(
            deal_id=deal_id,
            target_stage_id=target_stage_id,
            reason=answer_text,
            citation_ids=used_citation_ids,
            is_draft=True,
        )

        proposals.append({
            "proposal_id": str(uuid.uuid4()),
            "action_key": SidecarActionType.CRM_UPDATE_DEAL_STAGE.value,
            "sanitized_payload": {
                "deal_id": deal_id,
                "target_stage_id": target_stage_id,
                "reason": answer_text,
                "is_draft": True,
            },
            "evidence_ids": used_citation_ids,
            "estimated_risk": "MEDIUM",
        })
        requires_human = True

    elif query_type == DealQueryType.CLOSE_PROPOSAL:
        close_reason_val = (
            state.get("close_reason")
            or context.get("close_reason")
            or deal_context.get("close_reason")
        )
        closing_reason_id: Optional[int] = None
        closing_reason_code: Optional[str] = None

        if isinstance(close_reason_val, int):
            closing_reason_id = close_reason_val
        elif isinstance(close_reason_val, dict):
            c_id = close_reason_val.get("id") or close_reason_val.get("closing_reason_id")
            if c_id and str(c_id).isdigit():
                closing_reason_id = int(c_id)
            closing_reason_code = str(close_reason_val.get("code") or close_reason_val.get("closing_reason_code") or "") or None
        elif isinstance(close_reason_val, str):
            if close_reason_val.isdigit():
                closing_reason_id = int(close_reason_val)
            else:
                closing_reason_code = close_reason_val

        # INVAR-P10-04:
        # Strictly NO win_closing_date and NO payment creation in proposal
        close_proposal = DealCloseProposalDTO(
            deal_id=deal_id,
            closing_reason_id=closing_reason_id,
            closing_reason_code=closing_reason_code,
            reason=answer_text,
            citation_ids=used_citation_ids,
            is_draft=True,
        )

        proposals.append({
            "proposal_id": str(uuid.uuid4()),
            "action_key": SidecarActionType.CRM_CLOSE_DEAL.value,
            "sanitized_payload": {
                "deal_id": deal_id,
                "closing_reason_id": closing_reason_id,
                "closing_reason_code": closing_reason_code,
                "reason": answer_text,
                "is_draft": True,
            },
            "evidence_ids": used_citation_ids,
            "estimated_risk": "HIGH",
        })
        requires_human = True

    response_dto = DealGuidanceResponseDTO(
        status=DealGuidanceStatus.SUCCESS,
        summary=answer_text,
        next_step_draft=next_step_draft,
        stage_proposal=stage_proposal,
        close_proposal=close_proposal,
        confidence=min_confidence,
        uncertainty_tier=uncertainty,
        key_assumptions=key_assumptions,
        citations=raw_citations,
        grounded_citation_ids=used_citation_ids,
        is_draft=True,
        model_release=model_release,
        context_hash=context_hash,
    )

    duration_ms = (time.perf_counter() - start_time) * 1000
    steps_history = list(state.get("steps_history", []))
    steps_history.append({
        "step_index": current_step,
        "node_name": "deal_guidance_agent",
        "tokens_consumed": tokens_consumed,
        "duration_ms": duration_ms,
        "citation_ids": used_citation_ids,
    })

    return {
        "current_step": current_step + 1,
        "tools_invoked_count": state.get("tools_invoked_count", 0) + (1 if proposals else 0),
        "total_tokens_used": state.get("total_tokens_used", 0) + tokens_consumed,
        "output_text": response_dto.summary or str(response_dto.status.value),
        "deal_payload": response_dto.model_dump(),
        "proposals": proposals,
        "requires_human": requires_human,
        "requires_human_approval": requires_human,
        "execution_state": "COMPLETED",
        "steps_history": steps_history,
        "last_node": "deal_guidance_agent",
        "citation_ids": used_citation_ids,
        "uncertainty_tier": uncertainty.value if hasattr(uncertainty, "value") else str(uncertainty),
        "confidence": response_dto.confidence,
    }


def deal_guidance_agent(
    state: AgentGraphState,
    provider: Optional[BaseLLMProvider] = None,
) -> Dict[str, Any]:
    """Node entry point callable for StateGraph."""
    llm = provider or MockLLMProvider()
    return execute_deal_guidance_agent(state, llm)


def make_deal_guidance_node(provider: BaseLLMProvider):
    """Factory creating deal guidance reasoning node."""
    def node(state: AgentGraphState) -> Dict[str, Any]:
        return execute_deal_guidance_agent(state, provider)
    return node
