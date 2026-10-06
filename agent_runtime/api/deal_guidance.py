"""
Deal Guidance REST API Endpoints for Phase 10 (WP4).
Exposes BFF interfaces for:
- Deal AI Brief (read-only snapshot, ZERO mutation - INVAR-P10-01)
- Next Step Drafts (recommendations, is_draft=True, human_verification_required=True - INVAR-P10-01)
- Deal Stage Proposals (server authoritative classification - INVAR-P10-02, optimistic revision 409)
- Deal Close Proposals (dual-approval & CRITICAL risk tier - INVAR-P10-03, optimistic revision 409)
"""

import json
from typing import Any, Dict, Optional, Tuple

from django.http import JsonResponse
from django.utils.decorators import method_decorator
from django.views import View

from agent_runtime.admin_governance import find_forbidden_client_key
from agent_runtime.api.envelope import api_error, api_success
from agent_runtime.kill_switch import require_control_plane
from agent_runtime.models import ActionProposal
from agent_runtime.services.deal_guidance import (
    create_deal_close_proposal,
    create_deal_stage_proposal,
    create_next_step_draft,
    get_deal_summary,
)
from agent_runtime.services.deal_stage_classification import classify_deal_stage
from crm.models import Stage
from crm.services.dto import (
    EntityNotFoundError,
    InvariantViolationError,
    PermissionDeniedError,
    StaleRevisionError,
)


def _parse_json_body(request) -> Tuple[Optional[Dict[str, Any]], Optional[JsonResponse]]:
    """Parse JSON request body and enforce server-derived authority checks."""
    try:
        body_unicode = request.body.decode('utf-8') if request.body else "{}"
        payload = json.loads(body_unicode) if body_unicode else {}
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        return None, api_error(
            code="INVALID_JSON",
            message=f"Request body must be valid JSON: {str(exc)}",
            status_code=400,
        )

    if not isinstance(payload, dict):
        return None, api_error(
            code="VALIDATION_ERROR",
            message="Request JSON payload must be an object",
            status_code=400,
        )

    forbidden_key = find_forbidden_client_key(payload)
    if forbidden_key:
        return None, api_error(
            code="VALIDATION_ERROR",
            message=(
                f"Server-derived authority violation: field '{forbidden_key}' "
                f"cannot be supplied by client (INVAR-P10-02)"
            ),
            details={"forbidden_field": forbidden_key},
            status_code=400,
        )

    return payload, None


def _serialize_proposal(prop: ActionProposal) -> Dict[str, Any]:
    """Serialize ActionProposal into JSON-compliant dictionary."""
    return {
        "proposal_id": str(prop.id),
        "run_id": str(prop.run_id) if prop.run_id else None,
        "tool_call_id": prop.tool_call_id,
        "action_key": prop.action_key,
        "risk_tier": prop.risk_tier,
        "status": prop.status,
        "revision": prop.revision,
        "requires_dual_approval": prop.requires_dual_approval,
        "sanitized_input": prop.sanitized_input,
        "target_object_id": prop.target_object_id,
        "target_revision": prop.target_revision,
        "evidence_revision_ids": prop.evidence_revision_ids,
        "created_at": prop.created_at.isoformat() if prop.created_at else None,
    }


@method_decorator(require_control_plane, name='dispatch')
class DealAiBriefView(View):
    """
    GET /deals/{deal_id}/ai-brief (or /api/v1/deals/<int:deal_id>/ai-brief/)
    Returns read-only AI summary and payment counts for a Deal (INVAR-P10-01).
    Guarantees ZERO database mutations.
    """

    def get(self, request, deal_id: int, *args, **kwargs):
        if not request.user.is_authenticated:
            return api_error(
                code="AUTHENTICATION_REQUIRED",
                message="User must be authenticated",
                status_code=401,
            )

        try:
            summary_dto = get_deal_summary(deal_id=deal_id, actor=request.user)
        except EntityNotFoundError as exc:
            return api_error(
                code="NOT_FOUND",
                message=str(exc),
                status_code=404,
            )
        except PermissionDeniedError as exc:
            return api_error(
                code="FORBIDDEN",
                message=str(exc),
                status_code=403,
            )

        return api_success(data=summary_dto.model_dump(mode='json'), status_code=200)


@method_decorator(require_control_plane, name='dispatch')
class DealNextStepDraftView(View):
    """
    POST /deals/{deal_id}/next-step-drafts (or /api/v1/deals/<int:deal_id>/next-step-drafts/)
    Generates an AI next-step draft recommendation for Deal reps.
    Strictly read-only with ZERO database mutations on Deal (INVAR-P10-01).
    Enforces is_draft=True and human_verification_required=True.
    """

    def post(self, request, deal_id: int, *args, **kwargs):
        if not request.user.is_authenticated:
            return api_error(
                code="AUTHENTICATION_REQUIRED",
                message="User must be authenticated",
                status_code=401,
            )

        payload, error_response = _parse_json_body(request)
        if error_response:
            return error_response

        try:
            draft_dto = create_next_step_draft(
                deal_id=deal_id,
                actor=request.user,
                draft_data=payload,
            )
        except EntityNotFoundError as exc:
            return api_error(
                code="NOT_FOUND",
                message=str(exc),
                status_code=404,
            )
        except PermissionDeniedError as exc:
            return api_error(
                code="FORBIDDEN",
                message=str(exc),
                status_code=403,
            )
        except ValueError as exc:
            return api_error(
                code="VALIDATION_ERROR",
                message=str(exc),
                status_code=400,
            )

        return api_success(data=draft_dto.model_dump(mode='json'), status_code=200)


@method_decorator(require_control_plane, name='dispatch')
class DealStageProposalView(View):
    """
    POST /deals/{deal_id}/stage-proposals (or /api/v1/deals/<int:deal_id>/stage-proposals/)
    Creates an ActionProposal to transition Deal to a target Stage.
    Enforces:
    - Server-side authoritative classification (INVAR-P10-02/INVAR-P10-03).
    - Pessimistic row locking & optimistic revision check (HTTP 409).
    """

    def post(self, request, deal_id: int, *args, **kwargs):
        if not request.user.is_authenticated:
            return api_error(
                code="AUTHENTICATION_REQUIRED",
                message="User must be authenticated",
                status_code=401,
            )

        payload, error_response = _parse_json_body(request)
        if error_response:
            return error_response

        target_stage_id = payload.get('target_stage_id')
        if target_stage_id is None:
            return api_error(
                code="VALIDATION_ERROR",
                message="Field 'target_stage_id' is required",
                status_code=400,
            )
        try:
            target_stage_id = int(target_stage_id)
        except (ValueError, TypeError):
            return api_error(
                code="VALIDATION_ERROR",
                message="Field 'target_stage_id' must be an integer",
                status_code=400,
            )

        reason = str(payload.get('reason') or '').strip()
        if not reason:
            return api_error(
                code="VALIDATION_ERROR",
                message="Field 'reason' is required",
                status_code=400,
            )

        # Enforce server-authoritative classification (INVAR-P10-02)
        # If client passes a classification, verify it does not contradict server classification
        client_classification = payload.get('classification') or payload.get('proposed_classification')
        if client_classification is not None:
            target_stage = Stage.objects.filter(id=target_stage_id).first()
            if target_stage:
                auth_classification = classify_deal_stage(target_stage).value
                client_class_str = str(client_classification).strip()
                if client_class_str != auth_classification:
                    return api_error(
                        code="CLIENT_AUTHORITY_VIOLATION",
                        message=(
                            f"Client-supplied classification '{client_class_str}' rejected (INVAR-P10-02). "
                            f"Server authoritative classification is '{auth_classification}'."
                        ),
                        details={"expected": auth_classification, "provided": client_class_str},
                        status_code=400,
                    )

        client_context = payload.get('client_context')
        if not isinstance(client_context, dict):
            client_context = {}

        if 'expected_revision' in payload and 'expected_revision' not in client_context:
            client_context['expected_revision'] = payload['expected_revision']
        if 'citations' in payload and 'citations' not in client_context:
            client_context['citations'] = payload['citations']
        if 'evidence_ids' in payload and 'evidence_ids' not in client_context:
            client_context['evidence_ids'] = payload['evidence_ids']

        # Strictly strip client classification from context
        client_context.pop('classification', None)
        client_context.pop('proposed_classification', None)

        try:
            proposal = create_deal_stage_proposal(
                deal_id=deal_id,
                target_stage_id=target_stage_id,
                actor=request.user,
                reason=reason,
                client_context=client_context,
            )
        except EntityNotFoundError as exc:
            return api_error(
                code="NOT_FOUND",
                message=str(exc),
                status_code=404,
            )
        except PermissionDeniedError as exc:
            return api_error(
                code="FORBIDDEN",
                message=str(exc),
                status_code=403,
            )
        except StaleRevisionError as exc:
            return api_error(
                code="STALE_REVISION",
                message=str(exc),
                status_code=409,
            )
        except (InvariantViolationError, ValueError) as exc:
            return api_error(
                code="VALIDATION_ERROR",
                message=str(exc),
                status_code=400,
            )

        return api_success(data=_serialize_proposal(proposal), status_code=201)


@method_decorator(require_control_plane, name='dispatch')
class DealCloseProposalView(View):
    """
    POST /deals/{deal_id}/close-proposals (or /api/v1/deals/<int:deal_id>/close-proposals/)
    Creates an ActionProposal to close a Deal as won or lost.
    Enforces:
    - Strictly sets requires_dual_approval=True and risk_tier='CRITICAL'.
    - Preserves payment integrity plan (DEAL-01 & DEAL-02).
    - Optimistic revision checking (HTTP 409).
    """

    def post(self, request, deal_id: int, *args, **kwargs):
        if not request.user.is_authenticated:
            return api_error(
                code="AUTHENTICATION_REQUIRED",
                message="User must be authenticated",
                status_code=401,
            )

        payload, error_response = _parse_json_body(request)
        if error_response:
            return error_response

        success_reason = payload.get('success_reason')
        if success_reason is None:
            success_reason = payload.get('is_success_close')
        if success_reason is None:
            return api_error(
                code="VALIDATION_ERROR",
                message="Field 'success_reason' (boolean) is required",
                status_code=400,
            )
        success_reason = bool(success_reason)

        close_reason_id = payload.get('close_reason_id')
        if close_reason_id is None:
            return api_error(
                code="VALIDATION_ERROR",
                message="Field 'close_reason_id' is required",
                status_code=400,
            )
        try:
            close_reason_id = int(close_reason_id)
        except (ValueError, TypeError):
            return api_error(
                code="VALIDATION_ERROR",
                message="Field 'close_reason_id' must be an integer",
                status_code=400,
            )

        reason = str(payload.get('reason') or payload.get('close_reason') or '').strip()
        if not reason:
            return api_error(
                code="VALIDATION_ERROR",
                message="Field 'reason' is required",
                status_code=400,
            )

        client_context = payload.get('client_context')
        if not isinstance(client_context, dict):
            client_context = {}

        if 'expected_revision' in payload and 'expected_revision' not in client_context:
            client_context['expected_revision'] = payload['expected_revision']
        if 'citations' in payload and 'citations' not in client_context:
            client_context['citations'] = payload['citations']
        if 'evidence_ids' in payload and 'evidence_ids' not in client_context:
            client_context['evidence_ids'] = payload['evidence_ids']

        try:
            proposal = create_deal_close_proposal(
                deal_id=deal_id,
                success_reason=success_reason,
                close_reason_id=close_reason_id,
                actor=request.user,
                reason=reason,
                client_context=client_context,
            )
        except EntityNotFoundError as exc:
            return api_error(
                code="NOT_FOUND",
                message=str(exc),
                status_code=404,
            )
        except PermissionDeniedError as exc:
            return api_error(
                code="FORBIDDEN",
                message=str(exc),
                status_code=403,
            )
        except StaleRevisionError as exc:
            return api_error(
                code="STALE_REVISION",
                message=str(exc),
                status_code=409,
            )
        except (InvariantViolationError, ValueError) as exc:
            return api_error(
                code="VALIDATION_ERROR",
                message=str(exc),
                status_code=400,
            )

        return api_success(data=_serialize_proposal(proposal), status_code=201)
