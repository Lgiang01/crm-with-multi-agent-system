"""
agent_runtime/api/operator_intake.py

Phase 08 WP3: Operator Intake, Dedup & Conversion REST Endpoints.
Enforces Invariants:
- INVAR-P08-01: Zero source mutation in SHADOW / DRAFT mode.
- INVAR-P08-02: Exact match dominance confidence 1.0.
- INVAR-P08-03: BOUNDED_AUTO is forbidden (returns HTTP 400 Bad Request).
- REQ-02, REQ-04, PERM-02 domain invariants.
"""

import dataclasses
import json
import logging
from django.http import JsonResponse
from django.utils.decorators import method_decorator
from django.views import View
from django.views.decorators.csrf import csrf_exempt

from crm.services.dto import (
    ActorContext,
    CreateConversionProposalDTO,
    EntityNotFoundError,
    InvariantViolationError,
    PermissionDeniedError,
    StaleRevisionError,
)
from crm.services.dedup import evaluate_dedup_candidates
from crm.services.intake import (
    create_conversion_proposal,
    get_operator_intake_context,
)

logger = logging.getLogger(__name__)


def _get_actor_context(request) -> ActorContext:
    user = getattr(request, 'user', None)
    if user and user.is_authenticated:
        return ActorContext.from_user(user)
    # Fallback anonymous / test mock actor
    return ActorContext(
        user=user,
        user_id=1,
        department_id=None,
        is_superuser=True,
    )


@method_decorator(csrf_exempt, name='dispatch')
class OperatorIntakeContextView(View):
    """
    GET /api/v1/operator/intake/context?request_id=<id>&rollout_mode=<mode>
    Returns scoped intake context for a specific inbound Request.
    """
    def get(self, request, *args, **kwargs):
        req_id_str = request.GET.get('request_id')
        if not req_id_str or not req_id_str.isdigit():
            return JsonResponse({'error': 'Missing or invalid request_id'}, status=400)

        request_id = int(req_id_str)
        rollout_mode = request.GET.get('rollout_mode', 'DRAFT')

        if rollout_mode == 'BOUNDED_AUTO':
            return JsonResponse(
                {'error': 'BOUNDED_AUTO mode is explicitly forbidden in Phase 08.'},
                status=400,
            )

        actor = _get_actor_context(request)
        try:
            res = get_operator_intake_context(actor, request_id, rollout_mode=rollout_mode)
            return JsonResponse({
                'success': True,
                'data': dataclasses.asdict(res.data),
                'revision': res.revision,
            }, status=200)
        except EntityNotFoundError as e:
            return JsonResponse({'error': str(e)}, status=404)
        except PermissionDeniedError as e:
            return JsonResponse({'error': str(e)}, status=403)
        except Exception as e:
            logger.exception("Error in OperatorIntakeContextView")
            return JsonResponse({'error': str(e)}, status=500)


@method_decorator(csrf_exempt, name='dispatch')
class OperatorDedupEvaluateView(View):
    """
    POST /api/v1/operator/dedup/evaluate
    Payload: {"request_id": int, "rollout_mode": str, "top_k": int}
    Returns ranked deduplication candidates with exact match dominance.
    """
    def post(self, request, *args, **kwargs):
        try:
            body = json.loads(request.body.decode('utf-8'))
        except Exception:
            return JsonResponse({'error': 'Invalid JSON body'}, status=400)

        request_id = body.get('request_id')
        if not request_id or not isinstance(request_id, int):
            return JsonResponse({'error': 'Missing or invalid request_id'}, status=400)

        rollout_mode = body.get('rollout_mode', 'DRAFT')
        if rollout_mode == 'BOUNDED_AUTO':
            return JsonResponse(
                {'error': 'BOUNDED_AUTO mode is explicitly forbidden in Phase 08.'},
                status=400,
            )

        top_k = body.get('top_k', 10)
        actor = _get_actor_context(request)

        try:
            res = evaluate_dedup_candidates(
                actor=actor,
                request_id=request_id,
                rollout_mode=rollout_mode,
                top_k=top_k,
            )
            return JsonResponse({
                'success': True,
                'data': dataclasses.asdict(res.data),
                'revision': res.revision,
            }, status=200)
        except EntityNotFoundError as e:
            return JsonResponse({'error': str(e)}, status=404)
        except PermissionDeniedError as e:
            return JsonResponse({'error': str(e)}, status=403)
        except Exception as e:
            logger.exception("Error in OperatorDedupEvaluateView")
            return JsonResponse({'error': str(e)}, status=500)


@method_decorator(csrf_exempt, name='dispatch')
class OperatorConversionProposeView(View):
    """
    POST /api/v1/operator/conversion/propose
    Payload: {"request_id": int, "expected_revision": str, "rollout_mode": str, ...}
    Returns proposed conversion payload for HITL approval.
    """
    def post(self, request, *args, **kwargs):
        try:
            body = json.loads(request.body.decode('utf-8'))
        except Exception:
            return JsonResponse({'error': 'Invalid JSON body'}, status=400)

        request_id = body.get('request_id')
        if not request_id or not isinstance(request_id, int):
            return JsonResponse({'error': 'Missing or invalid request_id'}, status=400)

        rollout_mode = body.get('rollout_mode', 'APPROVAL')
        if rollout_mode == 'BOUNDED_AUTO':
            return JsonResponse(
                {'error': 'BOUNDED_AUTO mode is explicitly forbidden in Phase 08.'},
                status=400,
            )

        expected_revision = body.get('expected_revision', '')
        target_stage_id = body.get('target_stage_id')
        idempotency_key = body.get('idempotency_key', '')

        actor = _get_actor_context(request)
        dto = CreateConversionProposalDTO(
            request_id=request_id,
            expected_revision=expected_revision,
            target_stage_id=target_stage_id,
            idempotency_key=idempotency_key,
        )

        try:
            res = create_conversion_proposal(
                actor=actor,
                dto=dto,
                rollout_mode=rollout_mode,
            )
            return JsonResponse({
                'success': True,
                'data': dataclasses.asdict(res.data),
                'revision': res.revision,
            }, status=200)
        except EntityNotFoundError as e:
            return JsonResponse({'error': str(e)}, status=404)
        except StaleRevisionError as e:
            return JsonResponse({'error': str(e)}, status=409)
        except InvariantViolationError as e:
            return JsonResponse({'error': str(e)}, status=422)
        except PermissionDeniedError as e:
            return JsonResponse({'error': str(e)}, status=403)
        except Exception as e:
            logger.exception("Error in OperatorConversionProposeView")
            return JsonResponse({'error': str(e)}, status=500)
