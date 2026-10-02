import hashlib
import json
import uuid
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.utils.decorators import method_decorator
from django.views import View

from agent_runtime.api.envelope import api_error, api_success
from agent_runtime.kill_switch import require_control_plane
from agent_runtime.ledger.idempotency import canonical_json_hash
from agent_runtime.models import (
    ActionProposal,
    AgentRelease,
    AgentRun,
    OutboxEvent,
    OutboxStatus,
    ProposalStatus,
    RiskTier,
    RunStatus,
)
from agent_runtime.policy.actor_context import ActorContext


FORBIDDEN_CLIENT_KEYS = {
    'actor', 'actor_id', 'user', 'user_id',
    'department', 'department_id', 'scope', 'risk_level'
}


@method_decorator(require_control_plane, name='dispatch')
class AgentRunIngressView(View):
    """
    POST /api/v1/agent-runs: Ingress boundary for creating agent runs.
    Enforces INVAR-01 (Server-Derived Authority) and INVAR-03 (Idempotency).
    """

    def post(self, request, *args, **kwargs):
        if not request.user.is_authenticated:
            return api_error(
                code="AUTHENTICATION_REQUIRED",
                message="User must be authenticated to initiate an agent run",
                status_code=401
            )

        idempotency_key = request.headers.get('Idempotency-Key')
        if not idempotency_key:
            return api_error(
                code="MISSING_IDEMPOTENCY_KEY",
                message="Header 'Idempotency-Key' is required for initiating an agent run",
                status_code=400
            )

        try:
            body_unicode = request.body.decode('utf-8') if request.body else "{}"
            payload = json.loads(body_unicode) if body_unicode else {}
        except json.JSONDecodeError as exc:
            return api_error(
                code="INVALID_JSON",
                message=f"Request body must be valid JSON: {str(exc)}",
                status_code=400
            )

        # INVAR-01: Server-Derived Authority Enforcement
        for forbidden_key in FORBIDDEN_CLIENT_KEYS:
            if forbidden_key in payload:
                return api_error(
                    code="VALIDATION_ERROR",
                    message=(
                        f"Server-derived authority violation: field '{forbidden_key}' "
                        f"cannot be supplied by client (INVAR-01)"
                    ),
                    details={"forbidden_field": forbidden_key},
                    status_code=400
                )

        idempotency_key_hash = hashlib.sha256(idempotency_key.encode('utf-8')).hexdigest()
        context_hash = canonical_json_hash(payload)

        # INVAR-03: Check if run already exists for this actor and idempotency key
        existing_run = AgentRun.objects.filter(
            actor=request.user,
            idempotency_key_hash=idempotency_key_hash
        ).first()

        if existing_run:
            return api_success(
                data={
                    "run_id": str(existing_run.id),
                    "status": existing_run.status,
                    "target_revision": existing_run.target_revision,
                    "created_at": existing_run.created_at.isoformat(),
                    "updated_at": existing_run.updated_at.isoformat(),
                },
                meta={"replayed": True},
                status_code=200
            )

        # Pin active release if available
        active_release = AgentRelease.objects.filter(is_active=True).first()

        with transaction.atomic():
            new_run = AgentRun.objects.create(
                actor=request.user,
                release=active_release,
                idempotency_key_hash=idempotency_key_hash,
                context_hash=context_hash,
                status=RunStatus.RECEIVED,
            )

            # INVAR-04: OutboxEvent created in same transaction
            OutboxEvent.objects.create(
                business_key=f"run:{new_run.id}",
                event_type="agent_run.created",
                payload={
                    "run_id": str(new_run.id),
                    "actor_id": request.user.id,
                    "status": new_run.status,
                },
                redaction_class="STRICT_PII",
                status=OutboxStatus.PENDING,
            )

        return api_success(
            data={
                "run_id": str(new_run.id),
                "status": new_run.status,
                "target_revision": new_run.target_revision,
                "created_at": new_run.created_at.isoformat(),
                "updated_at": new_run.updated_at.isoformat(),
            },
            meta={"replayed": False},
            status_code=201
        )


@method_decorator(require_control_plane, name='dispatch')
class AgentRunDetailView(View):
    """
    GET /api/v1/agent-runs/<uuid:run_id>: Retrieve agent run status.
    Scoped by actor / department isolation (PERM-02).
    """

    def get(self, request, run_id, *args, **kwargs):
        if not request.user.is_authenticated:
            return api_error(
                code="AUTHENTICATION_REQUIRED",
                message="User must be authenticated",
                status_code=401
            )

        run = AgentRun.objects.filter(id=run_id).select_related('actor', 'release').first()
        if not run:
            return api_error(
                code="NOT_FOUND",
                message=f"AgentRun with id '{run_id}' not found",
                status_code=404
            )

        actor_context = ActorContext.from_user(request.user)

        # Scoping check: Superuser/Manager can view all, Operator only own runs or same dept
        if not (actor_context.is_superuser or actor_context.is_manager):
            if run.actor_id != request.user.id:
                run_actor_ctx = ActorContext.from_user(run.actor)
                if run_actor_ctx.department_id != actor_context.department_id:
                    return api_error(
                        code="FORBIDDEN",
                        message="Access denied: Cannot access runs outside your department (PERM-02)",
                        status_code=403
                    )

        proposals = list(run.proposals.values(
            'id', 'tool_call_id', 'action_key', 'risk_tier', 'status', 'created_at'
        ))

        for p in proposals:
            p['id'] = str(p['id'])
            p['created_at'] = p['created_at'].isoformat()

        return api_success(
            data={
                "run_id": str(run.id),
                "actor_id": run.actor_id,
                "actor_username": run.actor.username,
                "status": run.status,
                "target_revision": run.target_revision,
                "release_version": run.release.version if run.release else None,
                "proposals": proposals,
                "created_at": run.created_at.isoformat(),
                "updated_at": run.updated_at.isoformat(),
            }
        )


@method_decorator(require_control_plane, name='dispatch')
class ActionProposalListView(View):
    """
    GET /api/v1/proposals: Query governance proposals queue.
    """

    def get(self, request, *args, **kwargs):
        if not request.user.is_authenticated:
            return api_error(
                code="AUTHENTICATION_REQUIRED",
                message="User must be authenticated",
                status_code=401
            )

        actor_context = ActorContext.from_user(request.user)
        qs = ActionProposal.objects.select_related('run', 'run__actor').all()

        # Scope filtering
        if not (actor_context.is_superuser or actor_context.is_manager):
            qs = qs.filter(run__actor=request.user)

        status_param = request.GET.get('status')
        if status_param:
            qs = qs.filter(status=status_param)

        risk_param = request.GET.get('risk_tier')
        if risk_param:
            qs = qs.filter(risk_tier=risk_param)

        proposals_data = []
        for prop in qs.order_by('-created_at')[:50]:
            proposals_data.append({
                "proposal_id": str(prop.id),
                "run_id": str(prop.run_id),
                "tool_call_id": prop.tool_call_id,
                "action_key": prop.action_key,
                "risk_tier": prop.risk_tier,
                "status": prop.status,
                "actor_username": prop.run.actor.username,
                "created_at": prop.created_at.isoformat(),
            })

        return api_success(data={"proposals": proposals_data, "total": len(proposals_data)})
