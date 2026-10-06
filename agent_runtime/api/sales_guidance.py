"""
agent_runtime/api/sales_guidance.py

Phase 09 WP4: Cited Sales Guidance & Product Fit REST APIs.
Enforces Invariants:
- INVAR-P09-01: Zero Domain Mutation (Read-only Draft, forbidden APPLIED state, zero CRM mutations)
- INVAR-P09-02: Strict Pre-Retrieval ACL & Verified Citations Grounding
- INVAR-P09-03: Fail-Closed No-Answer (Zero fabricated confidence on evidence gap)
- PERM-02: Cross-department isolation and object-level permission enforcement
"""

import json
import logging
from typing import Any, Dict, Optional

from django.http import JsonResponse
from django.utils.decorators import method_decorator
from django.views import View
from django.views.decorators.csrf import csrf_exempt
from pydantic import ValidationError

from agent_runtime.api.envelope import api_error, api_success
from agent_runtime.dto.sales_guidance_dtos import (
    GuidanceStatus,
    ProductFitDraftDTO,
    SalesGuidanceRequestDTO,
    SalesGuidanceResponseDTO,
    scrub_pii,
)
from agent_runtime.policy.actor_context import ActorContext, check_actor_permission
from agent_runtime.policy.exceptions import PermissionDeniedError, TargetNotFoundError
from agent_runtime.services.sales_guidance import SalesGuidanceService
from crm.models import Deal, Output, Product, Request

logger = logging.getLogger(__name__)


def _format_validation_errors(e: ValidationError) -> list:
    """Formats Pydantic validation errors into JSON-serializable list."""
    formatted = []
    for err in e.errors():
        item = {
            "loc": list(err.get("loc", ())),
            "msg": str(err.get("msg", "")),
            "type": str(err.get("type", "")),
        }
        formatted.append(item)
    return formatted


class BaseSalesGuidanceView(View):
    """Base class for Sales Guidance REST views handling actor extraction and service instantiation."""

    def get_service(self) -> SalesGuidanceService:
        """Instantiates or provides SalesGuidanceService."""
        return SalesGuidanceService()

    def get_actor_context(self, request: Any) -> Optional[ActorContext]:
        """Resolves authenticated ActorContext from request or returns None if unauthenticated."""
        user = getattr(request, 'user', None)
        if not user or not user.is_authenticated:
            return None
        return ActorContext.from_request(request)


@method_decorator(csrf_exempt, name='dispatch')
class SalesGuidanceQueryView(BaseSalesGuidanceView):
    """
    POST /api/v1/sales/guidance/query & POST /sales/guidance/query
    Executes cited sales guidance retrieval, real-time revalidation, and response generation.
    Enforces PERM-02, INVAR-P09-01, INVAR-P09-02, and INVAR-P09-03.
    """

    def post(self, request, *args, **kwargs) -> JsonResponse:
        # 1. Authentication
        if not request.user or not request.user.is_authenticated:
            return api_error(code="UNAUTHENTICATED", message="Authentication required.", status_code=401)

        try:
            actor = ActorContext.from_request(request)
        except PermissionDeniedError as e:
            return api_error(code="UNAUTHENTICATED", message=str(e), status_code=401)

        # 2. Body Parsing & JSON Validation
        try:
            if not request.body:
                return api_error(code="VALIDATION_ERROR", message="Request body cannot be empty.", status_code=400)
            body = json.loads(request.body.decode('utf-8'))
            if not isinstance(body, dict):
                return api_error(code="VALIDATION_ERROR", message="Request body must be a JSON object.", status_code=400)
        except (json.JSONDecodeError, UnicodeDecodeError) as e:
            return api_error(code="INVALID_JSON", message=f"Invalid JSON body: {str(e)}", status_code=400)

        # 3. DTO Validation
        try:
            dto = SalesGuidanceRequestDTO.model_validate(body)
        except ValidationError as e:
            return api_error(code="VALIDATION_ERROR", message="Validation error.", details=_format_validation_errors(e), status_code=400)
        except ValueError as e:
            return api_error(code="VALIDATION_ERROR", message=str(e), status_code=400)

        # 4. Object-Level Access Verification (PERM-02)
        if dto.deal_id is not None:
            try:
                deal = Deal.objects.select_related('stage', 'company', 'contact').get(id=dto.deal_id)
            except Deal.DoesNotExist:
                return api_error(code="NOT_FOUND", message=f"Deal {dto.deal_id} not found.", status_code=404)
            if not check_actor_permission(actor, deal) and not actor.check_permission(deal):
                return api_error(code="FORBIDDEN", message=f"Actor lacks permission on Deal {dto.deal_id}.", status_code=403)

        if dto.request_id is not None:
            try:
                req = Request.objects.select_related('lead', 'contact', 'company').get(id=dto.request_id)
            except Request.DoesNotExist:
                return api_error(code="NOT_FOUND", message=f"Request {dto.request_id} not found.", status_code=404)
            if not check_actor_permission(actor, req) and not actor.check_permission(req):
                return api_error(code="FORBIDDEN", message=f"Actor lacks permission on Request {dto.request_id}.", status_code=403)

        # 5. Service Execution
        try:
            service = self.get_service()
            response_dto = service.get_sales_guidance(dto, actor)
        except TargetNotFoundError as e:
            return api_error(code="NOT_FOUND", message=str(e), status_code=404)
        except PermissionDeniedError as e:
            return api_error(code="FORBIDDEN", message=str(e), status_code=403)
        except Exception as e:
            logger.exception("Error executing sales guidance query")
            return api_error(code="INTERNAL_ERROR", message=str(e), status_code=500)

        return api_success(data=response_dto.model_dump(mode='json'))


@method_decorator(csrf_exempt, name='dispatch')
class SalesProductRecommendationsView(BaseSalesGuidanceView):
    """
    POST /api/v1/sales/guidance/recommendations & POST /sales/guidance/recommendations
    Generates read-only product fit recommendations draft.
    Enforces INVAR-P09-01 (Zero CRM mutation, always is_draft=True).
    """

    def post(self, request, *args, **kwargs) -> JsonResponse:
        # 1. Authentication
        if not request.user or not request.user.is_authenticated:
            return api_error(code="UNAUTHENTICATED", message="Authentication required.", status_code=401)

        try:
            actor = ActorContext.from_request(request)
        except PermissionDeniedError as e:
            return api_error(code="UNAUTHENTICATED", message=str(e), status_code=401)

        # 2. Body Parsing & JSON Validation
        try:
            if not request.body:
                return api_error(code="VALIDATION_ERROR", message="Request body cannot be empty.", status_code=400)
            body = json.loads(request.body.decode('utf-8'))
            if not isinstance(body, dict):
                return api_error(code="VALIDATION_ERROR", message="Request body must be a JSON object.", status_code=400)
        except (json.JSONDecodeError, UnicodeDecodeError) as e:
            return api_error(code="INVALID_JSON", message=f"Invalid JSON body: {str(e)}", status_code=400)

        # 3. Input Validation
        raw_deal_id = body.get('deal_id')
        raw_request_id = body.get('request_id')

        if raw_deal_id is None and raw_request_id is None:
            return api_error(code="VALIDATION_ERROR", message="Either deal_id or request_id must be provided.", status_code=400)
        if raw_deal_id is not None and raw_request_id is not None:
            return api_error(code="VALIDATION_ERROR", message="Provide either deal_id or request_id, not both.", status_code=400)

        deal_id = None
        request_id = None

        if raw_deal_id is not None:
            try:
                deal_id = int(raw_deal_id)
                if deal_id < 1:
                    raise ValueError()
            except (ValueError, TypeError):
                return api_error(code="VALIDATION_ERROR", message="deal_id must be a positive integer.", status_code=400)

        if raw_request_id is not None:
            try:
                request_id = int(raw_request_id)
                if request_id < 1:
                    raise ValueError()
            except (ValueError, TypeError):
                return api_error(code="VALIDATION_ERROR", message="request_id must be a positive integer.", status_code=400)

        # 4. Object-Level Access Verification (PERM-02)
        if deal_id is not None:
            try:
                deal = Deal.objects.select_related('stage', 'company', 'contact').get(id=deal_id)
            except Deal.DoesNotExist:
                return api_error(code="NOT_FOUND", message=f"Deal {deal_id} not found.", status_code=404)
            if not check_actor_permission(actor, deal) and not actor.check_permission(deal):
                return api_error(code="FORBIDDEN", message=f"Actor lacks permission on Deal {deal_id}.", status_code=403)

        if request_id is not None:
            try:
                req = Request.objects.select_related('lead', 'contact', 'company').get(id=request_id)
            except Request.DoesNotExist:
                return api_error(code="NOT_FOUND", message=f"Request {request_id} not found.", status_code=404)
            if not check_actor_permission(actor, req) and not actor.check_permission(req):
                return api_error(code="FORBIDDEN", message=f"Actor lacks permission on Request {request_id}.", status_code=403)

        # 5. Service Execution
        try:
            service = self.get_service()
            draft_dto = service.get_product_recommendations(
                deal_id=deal_id,
                request_id=request_id,
                actor=actor,
            )
        except TargetNotFoundError as e:
            return api_error(code="NOT_FOUND", message=str(e), status_code=404)
        except PermissionDeniedError as e:
            return api_error(code="FORBIDDEN", message=str(e), status_code=403)
        except Exception as e:
            logger.exception("Error generating product recommendations")
            return api_error(code="INTERNAL_ERROR", message=str(e), status_code=500)

        return api_success(data=draft_dto.model_dump(mode='json'))


class SalesGuidanceContextView(BaseSalesGuidanceView):
    """
    GET /api/v1/sales/guidance/context & GET /sales/guidance/context
    Retrieves sanitized context summary for a Deal or Request without PII.
    Enforces PERM-02 and INVAR-P09-01.
    """

    def get(self, request, *args, **kwargs) -> JsonResponse:
        # 1. Authentication
        if not request.user or not request.user.is_authenticated:
            return api_error(code="UNAUTHENTICATED", message="Authentication required.", status_code=401)

        try:
            actor = ActorContext.from_request(request)
        except PermissionDeniedError as e:
            return api_error(code="UNAUTHENTICATED", message=str(e), status_code=401)

        # 2. Query Parameters Validation
        deal_id_str = request.GET.get('deal_id')
        request_id_str = request.GET.get('request_id')

        if not deal_id_str and not request_id_str:
            return api_error(code="VALIDATION_ERROR", message="Either deal_id or request_id query parameter must be provided.", status_code=400)
        if deal_id_str and request_id_str:
            return api_error(code="VALIDATION_ERROR", message="Provide either deal_id or request_id, not both.", status_code=400)

        deal_id = None
        request_id = None

        if deal_id_str is not None:
            try:
                deal_id = int(deal_id_str)
                if deal_id < 1:
                    raise ValueError()
            except (ValueError, TypeError):
                return api_error(code="VALIDATION_ERROR", message="deal_id must be a positive integer.", status_code=400)

        if request_id_str is not None:
            try:
                request_id = int(request_id_str)
                if request_id < 1:
                    raise ValueError()
            except (ValueError, TypeError):
                return api_error(code="VALIDATION_ERROR", message="request_id must be a positive integer.", status_code=400)

        # 3. Object-Level Access Verification and Sanitized Context Construction (PERM-02)
        if deal_id is not None:
            try:
                deal = Deal.objects.select_related('stage', 'department', 'owner', 'currency').get(id=deal_id)
            except Deal.DoesNotExist:
                return api_error(code="NOT_FOUND", message=f"Deal {deal_id} not found.", status_code=404)
            if not check_actor_permission(actor, deal) and not actor.check_permission(deal):
                return api_error(code="FORBIDDEN", message=f"Actor lacks permission on Deal {deal_id}.", status_code=403)

            outputs = Output.objects.filter(deal=deal).select_related('product')
            products = [
                {"id": o.product.id, "name": scrub_pii(o.product.name)}
                for o in outputs if o.product
            ]

            dept_name = None
            if deal.department:
                dept_name = deal.department.name
            elif deal.owner and hasattr(deal.owner, 'groups'):
                dept_group = deal.owner.groups.filter(department__isnull=False).first()
                dept_name = dept_group.name if dept_group else None

            stage_name = str(deal.stage.name if deal.stage else "UNKNOWN")

            context_data = {
                "id": deal.id,
                "title": scrub_pii(deal.name),
                "name": scrub_pii(deal.name),
                "department": dept_name,
                "status": stage_name,
                "stage": stage_name,
                "amount": str(deal.amount) if deal.amount is not None else "0",
                "currency": str(deal.currency.name) if getattr(deal, 'currency', None) else "USD",
                "interested_products": products,
                "products": products,
                "description": scrub_pii(deal.description or ""),
            }
            return api_success(data=context_data)

        if request_id is not None:
            try:
                req = Request.objects.select_related('department', 'owner').get(id=request_id)
            except Request.DoesNotExist:
                return api_error(code="NOT_FOUND", message=f"Request {request_id} not found.", status_code=404)
            if not check_actor_permission(actor, req) and not actor.check_permission(req):
                return api_error(code="FORBIDDEN", message=f"Actor lacks permission on Request {request_id}.", status_code=403)

            products = [
                {"id": p.id, "name": scrub_pii(p.name)}
                for p in req.products.all()
            ]

            dept_name = None
            if req.department:
                dept_name = req.department.name
            elif req.owner and hasattr(req.owner, 'groups'):
                dept_group = req.owner.groups.filter(department__isnull=False).first()
                dept_name = dept_group.name if dept_group else None

            if req.duplicate:
                req_status = "DUPLICATE"
            elif req.deal_id:
                req_status = "CONVERTED"
            elif req.pending:
                req_status = "PENDING"
            else:
                req_status = "ACTIVE"

            context_data = {
                "id": req.id,
                "title": scrub_pii(req.request_for or ""),
                "name": scrub_pii(req.request_for or ""),
                "department": dept_name,
                "status": req_status,
                "interested_products": products,
                "products": products,
                "description": scrub_pii(req.description or ""),
            }
            return api_success(data=context_data)

        return api_error(code="VALIDATION_ERROR", message="Invalid request parameters.", status_code=400)
