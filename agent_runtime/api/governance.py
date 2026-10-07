"""
Governance REST API Endpoints for Phase 05 (WP2).
Enforces Invariants:
- INVAR-P05-01: Atomic Claiming via ApprovalService / RejectionService / ReconciliationService
- INVAR-P05-02: Zero-Client Authority (100% server-derived ActorContext, HTTP 400 on client authority keys)
- INVAR-P05-04: Zero Domain Mutation on Reject
- INVAR-P05-05: No Blind Retry on NEEDS_ATTENTION (evidence_note >= 10 chars mandatory)
- INVAR-P05-06: ACL Projection & Redaction via GovernanceProjectionService & DiffService
"""

import json
from typing import Any, Dict, List, Optional, Tuple

from django.core.paginator import Paginator
from django.db import transaction
from django.http import JsonResponse
from django.utils.decorators import method_decorator
from django.views import View

from agent_runtime.admin_governance import (
    FORBIDDEN_CLIENT_AUTHORITY_KEYS,
    GovernanceControlPlaneAdmin,
    find_forbidden_client_key,
    has_governance_role,
)
from agent_runtime.api.envelope import api_error, api_success
from agent_runtime.kill_switch import require_governance_cockpit
from agent_runtime.models import (
    ActionProposal,
    OutboxEvent,
    OutboxStatus,
    PolicyVerdict,
    ProposalStatus,
    RunStatus,
)
from agent_runtime.policy.actor_context import ActorContext
from agent_runtime.services.approval import (
    ApprovalService,
    is_admin,
    resolve_proposal_department_id,
)
from agent_runtime.services.diff import DiffService
from agent_runtime.services.exceptions import (
    AlreadyClaimed,
    CrossDepartmentAccess,
    InsufficientPermission,
    InvalidRejectionReason,
    ProposalNotClaimable,
    RevisionConflict,
)
from crm.services.dto import InvariantViolationError
from agent_runtime.ledger.exceptions import (
    AmbiguousExecutionError,
    ConflictError,
    LedgerError,
)
from agent_runtime.services.projection import GovernanceProjectionService
from agent_runtime.services.reconciliation import (
    InsufficientEvidenceError,
    InvalidStateError,
    ProposalNotFoundError,
    ReconciliationConflictError,
    ReconciliationPermissionError,
    ReconciliationService,
)
from agent_runtime.services.redaction import RedactionService
from agent_runtime.services.rejection import RejectionService
from agent_runtime.services.release_control import (
    CannotRevokeOnlyActiveReleaseError,
    KnowledgePointerNotFoundError,
    KnowledgeRunNotFoundError,
    ReleaseControlService,
    ReleaseNotFoundError,
    ReleasePermissionError,
    StaleVersionError,
    VersionTokenMismatchError,
)


VALID_RESOLUTIONS = {
    'OVERRIDE_APPROVE': ProposalStatus.APPROVED,
    'OVERRIDE_REJECT': ProposalStatus.REJECTED,
    'FORCE_CANCEL': ProposalStatus.CANCELLED,
}


def _parse_json_body(request) -> Tuple[Optional[Dict[str, Any]], Optional[JsonResponse]]:
    """Parse JSON request body and enforce Zero-Client Authority (INVAR-P05-02)."""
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
                f"cannot be supplied by client (INVAR-P05-02)"
            ),
            details={"forbidden_field": forbidden_key},
            status_code=400,
        )

    return payload, None


def _build_api_timeline(
    proposal: ActionProposal,
    projected: Any,
    actor: ActorContext,
) -> List[Dict[str, Any]]:
    """Build JSON-serializable audit timeline for a proposal."""
    is_adm = is_admin(actor)
    events: List[Dict[str, Any]] = []

    events.append({
        "step": "CREATED",
        "title": "Proposal Created",
        "timestamp": proposal.created_at.isoformat() if proposal.created_at else None,
        "actor": (
            proposal.run.actor.username
            if (proposal.run and proposal.run.actor)
            else "system"
        ),
        "status": proposal.status,
        "detail": f"Action '{proposal.action_key}' proposed.",
    })

    for decision in proposal.policy_decisions.order_by('decided_at'):
        events.append({
            "step": "POLICY_DECISION",
            "title": f"Policy Decision: {decision.verdict}",
            "timestamp": decision.decided_at.isoformat() if decision.decided_at else None,
            "actor": decision.evaluator_version or "PolicyEvaluator",
            "status": decision.verdict,
            "reason_code": decision.reason_code,
            "detail": f"Policy v{decision.policy_version} verdict {decision.verdict}.",
        })

    if proposal.claimed_at:
        events.append({
            "step": "CLAIMED",
            "title": "Atomically Claimed",
            "timestamp": proposal.claimed_at.isoformat(),
            "actor": projected.claimed_by_username,
            "status": "CLAIMED",
            "detail": f"Claimed at revision v{proposal.revision}.",
        })

    if proposal.status in (ProposalStatus.APPROVED, ProposalStatus.EXECUTED) and projected.approved_by_username:
        ts = proposal.resolved_at or proposal.claimed_at or proposal.created_at
        events.append({
            "step": "APPROVED",
            "title": "Proposal Approved",
            "timestamp": ts.isoformat() if ts else None,
            "actor": projected.approved_by_username,
            "status": ProposalStatus.APPROVED,
            "detail": "Approved by authorized human reviewer.",
        })

    if proposal.status == ProposalStatus.REJECTED:
        reason = projected.rejection_reason
        if not is_adm and isinstance(reason, str):
            reason = RedactionService.redact_text(reason)
        ts = proposal.resolved_at or proposal.created_at
        events.append({
            "step": "REJECTED",
            "title": "Proposal Rejected (Zero Domain Mutation)",
            "timestamp": ts.isoformat() if ts else None,
            "actor": projected.rejected_by_username,
            "status": ProposalStatus.REJECTED,
            "detail": reason,
        })

    if proposal.reconciliation_note:
        note = projected.reconciliation_note
        if not is_adm and isinstance(note, str):
            note = RedactionService.redact_text(note)
        ts = proposal.resolved_at or proposal.created_at
        events.append({
            "step": "RECONCILED",
            "title": "Reconciled",
            "timestamp": ts.isoformat() if ts else None,
            "actor": projected.approved_by_username or projected.rejected_by_username or "Admin",
            "status": proposal.status,
            "detail": note,
        })

    if proposal.run:
        for inv in proposal.run.tool_invocations.filter(tool_call_id=proposal.tool_call_id).order_by('created_at'):
            ts = inv.completed_at or inv.created_at
            events.append({
                "step": "EXECUTED",
                "title": f"Ledger Execution ({inv.status})",
                "timestamp": ts.isoformat() if ts else None,
                "actor": "ExecutionLedger",
                "status": inv.status,
                "result_hash": inv.result_payload_hash,
                "detail": f"Command '{inv.command_name}' recorded.",
            })

    return events


@method_decorator(require_governance_cockpit, name='dispatch')
class GovernanceProposalListView(View):
    """
    GET /api/v1/governance/proposals
    Lists proposals in actor's department scope, projected & redacted via GovernanceProjectionService.
    """

    def get(self, request, *args, **kwargs):
        if not request.user.is_authenticated:
            return api_error(
                code="AUTHENTICATION_REQUIRED",
                message="User must be authenticated",
                status_code=401,
            )

        forbidden_key = find_forbidden_client_key(request.GET, allowed_keys=('risk_tier',))
        if forbidden_key:
            return api_error(
                code="VALIDATION_ERROR",
                message=(
                    f"Server-derived authority violation: field '{forbidden_key}' "
                    f"cannot be supplied by client (INVAR-P05-02)"
                ),
                details={"forbidden_field": forbidden_key},
                status_code=400,
            )

        actor_ctx = ActorContext.from_user(request.user)
        if not has_governance_role(actor_ctx):
            return api_error(
                code="FORBIDDEN",
                message="User lacks governance permissions to view proposal queue",
                status_code=403,
            )

        qs = (
            ActionProposal.objects.select_related(
                'run',
                'run__actor',
                'run__department',
                'run__release',
                'claimed_by',
                'approved_by',
                'rejected_by',
                'target_content_type',
            )
            .prefetch_related('policy_decisions')
            .order_by('-created_at', '-id')
        )

        tab_param = (request.GET.get('tab') or request.GET.get('scope') or 'ALL').upper().strip()
        status_param = request.GET.get('status', '').upper().strip()
        risk_param = request.GET.get('risk_tier', '').upper().strip()

        scoped_list: List[ActionProposal] = []
        for prop in qs:
            if not is_admin(actor_ctx):
                prop_dept_id = resolve_proposal_department_id(prop)
                if actor_ctx.department_id is None or prop_dept_id != actor_ctx.department_id:
                    continue

            if tab_param in ('WAITING_HUMAN', 'BLOCKED', 'NEEDS_ATTENTION', 'MY_APPROVALS', 'MY-APPROVALS'):
                if not GovernanceControlPlaneAdmin._matches_tab(prop, tab_param, actor_ctx):
                    continue

            if status_param:
                if status_param == 'NEEDS_ATTENTION':
                    if not GovernanceControlPlaneAdmin._matches_tab(prop, 'NEEDS_ATTENTION', actor_ctx):
                        continue
                elif status_param == 'WAITING_HUMAN':
                    if not GovernanceControlPlaneAdmin._matches_tab(prop, 'WAITING_HUMAN', actor_ctx):
                        continue
                elif prop.status != status_param and (not prop.run or prop.run.status != status_param):
                    continue

            if risk_param and prop.risk_tier != risk_param:
                continue

            scoped_list.append(prop)

        try:
            page_size = min(max(int(request.GET.get('page_size', 20)), 1), 100)
        except (ValueError, TypeError):
            page_size = 20

        paginator = Paginator(scoped_list, page_size)
        page_obj = paginator.get_page(request.GET.get('page', 1))

        projected_items = GovernanceProjectionService.project_queryset(
            page_obj.object_list,
            actor_ctx,
        )
        serialized_items = []
        for proj in projected_items:
            d = proj.to_dict()
            d['proposal_id'] = proj.id
            d['created_at'] = proj.created_at.isoformat() if proj.created_at else None
            d['claimed_at'] = proj.claimed_at.isoformat() if proj.claimed_at else None
            d['resolved_at'] = proj.resolved_at.isoformat() if proj.resolved_at else None
            d['expires_at'] = proj.expires_at.isoformat() if proj.expires_at else None
            serialized_items.append(d)

        return api_success(
            data={
                "proposals": serialized_items,
                "total": paginator.count,
                "page": page_obj.number,
                "num_pages": paginator.num_pages,
                "page_size": page_size,
            }
        )


@method_decorator(require_governance_cockpit, name='dispatch')
class GovernanceProposalDetailView(View):
    """
    GET /api/v1/governance/proposals/<uuid:proposal_id>
    Returns ACL-projected proposal detail, DiffService comparison, and audit timeline.
    """

    def get(self, request, proposal_id, *args, **kwargs):
        if not request.user.is_authenticated:
            return api_error(
                code="AUTHENTICATION_REQUIRED",
                message="User must be authenticated",
                status_code=401,
            )

        forbidden_key = find_forbidden_client_key(request.GET)
        if forbidden_key:
            return api_error(
                code="VALIDATION_ERROR",
                message=(
                    f"Server-derived authority violation: field '{forbidden_key}' "
                    f"cannot be supplied by client (INVAR-P05-02)"
                ),
                details={"forbidden_field": forbidden_key},
                status_code=400,
            )

        actor_ctx = ActorContext.from_user(request.user)
        if not has_governance_role(actor_ctx):
            return api_error(
                code="FORBIDDEN",
                message="User lacks governance permissions to view proposal detail",
                status_code=403,
            )

        proposal = (
            ActionProposal.objects.select_related(
                'run',
                'run__actor',
                'run__department',
                'run__release',
                'claimed_by',
                'approved_by',
                'rejected_by',
                'target_content_type',
            )
            .prefetch_related('policy_decisions', 'run__tool_invocations')
            .filter(id=proposal_id)
            .first()
        )
        if not proposal:
            return api_error(
                code="NOT_FOUND",
                message=f"ActionProposal with id '{proposal_id}' not found",
                status_code=404,
            )

        # Enforce Cross-Department Isolation (PERM-02 / INVAR-P05-06)
        if not is_admin(actor_ctx):
            prop_dept_id = resolve_proposal_department_id(proposal)
            if actor_ctx.department_id is None or prop_dept_id != actor_ctx.department_id:
                return api_error(
                    code="FORBIDDEN",
                    message="Cross-department access to proposal is denied (PERM-02)",
                    status_code=403,
                )

        projected = GovernanceProjectionService.project_proposal(proposal, actor_ctx)
        proposal_diff = DiffService.compute_proposal_diff(proposal, actor_ctx)
        timeline = _build_api_timeline(proposal, projected, actor_ctx)

        proj_dict = projected.to_dict()
        proj_dict['proposal_id'] = projected.id
        proj_dict['created_at'] = projected.created_at.isoformat() if projected.created_at else None
        proj_dict['claimed_at'] = projected.claimed_at.isoformat() if projected.claimed_at else None
        proj_dict['resolved_at'] = projected.resolved_at.isoformat() if projected.resolved_at else None
        proj_dict['expires_at'] = projected.expires_at.isoformat() if projected.expires_at else None

        response_data = {
            **proj_dict,
            "proposal": proj_dict,
            "diff": proposal_diff.to_dict(),
            "diff_fields": [
                {**df.to_dict(), "change_type": df.change_type}
                for df in proposal_diff.fields
            ],
            "timeline": timeline,
        }
        return api_success(data=response_data)


@method_decorator(require_governance_cockpit, name='dispatch')
class GovernanceProposalApproveView(View):
    """
    POST /api/v1/governance/proposals/<uuid:proposal_id>/approve
    Atomically claims and approves proposal via ApprovalService (INVAR-P05-01 & INVAR-P05-02).
    """

    def post(self, request, proposal_id, *args, **kwargs):
        if not request.user.is_authenticated:
            return api_error(
                code="AUTHENTICATION_REQUIRED",
                message="User must be authenticated",
                status_code=401,
            )

        payload, error_response = _parse_json_body(request)
        if error_response:
            return error_response

        actor_ctx = ActorContext.from_user(request.user)
        expected_revision = payload.get('expected_revision')
        if expected_revision is not None:
            try:
                expected_revision = int(expected_revision)
            except (ValueError, TypeError):
                return api_error(
                    code="VALIDATION_ERROR",
                    message="expected_revision must be an integer",
                    status_code=400,
                )

        idempotency_key = (
            request.headers.get('Idempotency-Key')
            or payload.get('idempotency_key')
        )
        role = payload.get('role')
        note = str(payload.get('note') or '')

        try:
            result = ApprovalService.approve_proposal(
                proposal_id=proposal_id,
                actor=actor_ctx,
                expected_revision=expected_revision,
                idempotency_key=idempotency_key,
                role=role,
                note=note,
            )
        except (CrossDepartmentAccess, InsufficientPermission) as exc:
            return api_error(
                code="FORBIDDEN",
                message=str(exc),
                status_code=403,
            )
        except InvariantViolationError as exc:
            return api_error(
                code="INVARIANT_VIOLATION",
                message=str(exc),
                status_code=403,
            )
        except RevisionConflict as exc:
            return api_error(
                code="REVISION_CONFLICT",
                message=str(exc),
                details={
                    "expected_revision": exc.expected_revision,
                    "current_revision": exc.current_revision,
                },
                status_code=409,
            )
        except ConflictError as exc:
            return api_error(
                code="CONFLICT",
                message=str(exc),
                status_code=409,
            )
        except AlreadyClaimed as exc:
            return api_error(
                code="ALREADY_CLAIMED",
                message=str(exc),
                details={"claimed_by": exc.claimed_by},
                status_code=409,
            )
        except ProposalNotClaimable as exc:
            if "does not exist" in str(exc):
                return api_error(code="NOT_FOUND", message=str(exc), status_code=404)
            return api_error(code="INVALID_STATE", message=str(exc), status_code=409)
        except (AmbiguousExecutionError, LedgerError) as exc:
            return api_error(
                code="DOMAIN_EXECUTION_ERROR",
                message=str(exc),
                status_code=422,
            )
        except ValueError as exc:
            return api_error(
                code="VALIDATION_ERROR",
                message=str(exc),
                status_code=400,
            )

        if not result.get('is_partially_approved'):
            result['status'] = ProposalStatus.APPROVED.value
            result['is_partially_approved'] = False

        return api_success(data=result, status_code=200)


@method_decorator(require_governance_cockpit, name='dispatch')
class GovernanceProposalRejectView(View):
    """
    POST /api/v1/governance/proposals/<uuid:proposal_id>/reject
    Atomically rejects proposal via ApprovalService with Fast-Fail (INVAR-P10-02)
    and Zero Domain Mutation (INVAR-P05-04).
    """

    def post(self, request, proposal_id, *args, **kwargs):
        if not request.user.is_authenticated:
            return api_error(
                code="AUTHENTICATION_REQUIRED",
                message="User must be authenticated",
                status_code=401,
            )

        payload, error_response = _parse_json_body(request)
        if error_response:
            return error_response

        actor_ctx = ActorContext.from_user(request.user)
        rejection_reason = str(
            payload.get('rejection_reason') or payload.get('reason') or ''
        ).strip()
        expected_revision = payload.get('expected_revision')
        if expected_revision is not None:
            try:
                expected_revision = int(expected_revision)
            except (ValueError, TypeError):
                return api_error(
                    code="VALIDATION_ERROR",
                    message="expected_revision must be an integer",
                    status_code=400,
                )

        role = payload.get('role')
        note = str(payload.get('note') or '')

        try:
            result = ApprovalService.reject_proposal(
                proposal_id=proposal_id,
                actor=actor_ctx,
                rejection_reason=rejection_reason,
                role=role,
                note=note,
                expected_revision=expected_revision,
            )
        except InvalidRejectionReason as exc:
            return api_error(
                code="INVALID_REJECTION_REASON",
                message=str(exc),
                status_code=400,
            )
        except (CrossDepartmentAccess, InsufficientPermission) as exc:
            return api_error(
                code="FORBIDDEN",
                message=str(exc),
                status_code=403,
            )
        except InvariantViolationError as exc:
            return api_error(
                code="INVARIANT_VIOLATION",
                message=str(exc),
                status_code=403,
            )
        except RevisionConflict as exc:
            return api_error(
                code="REVISION_CONFLICT",
                message=str(exc),
                details={
                    "expected_revision": exc.expected_revision,
                    "current_revision": exc.current_revision,
                },
                status_code=409,
            )
        except ProposalNotClaimable as exc:
            if "does not exist" in str(exc):
                return api_error(code="NOT_FOUND", message=str(exc), status_code=404)
            return api_error(code="INVALID_STATE", message=str(exc), status_code=409)
        except ValueError as exc:
            return api_error(
                code="VALIDATION_ERROR",
                message=str(exc),
                status_code=400,
            )

        return api_success(data=result, status_code=200)


@method_decorator(require_governance_cockpit, name='dispatch')
class GovernanceProposalReconcileView(View):
    """
    POST /api/v1/governance/proposals/<uuid:proposal_id>/reconcile
    Reconciles proposals in NEEDS_ATTENTION via ReconciliationService (INVAR-P05-05).
    """

    def post(self, request, proposal_id, *args, **kwargs):
        if not request.user.is_authenticated:
            return api_error(
                code="AUTHENTICATION_REQUIRED",
                message="User must be authenticated",
                status_code=401,
            )

        payload, error_response = _parse_json_body(request)
        if error_response:
            return error_response

        actor_ctx = ActorContext.from_user(request.user)
        resolution = str(payload.get('resolution', '')).strip()
        evidence_note = str(payload.get('evidence_note', '')).strip()
        execute_flag = bool(payload.get('execute', False))

        # Cross-department isolation check for non-superusers (PERM-02)
        if not is_admin(actor_ctx):
            proposal_obj = ActionProposal.objects.select_related('run').filter(id=proposal_id).first()
            if proposal_obj:
                prop_dept_id = resolve_proposal_department_id(proposal_obj)
                if actor_ctx.department_id is None or (prop_dept_id is not None and prop_dept_id != actor_ctx.department_id):
                    return api_error(
                        code="FORBIDDEN",
                        message="Cross-department reconciliation denied (PERM-02)",
                        status_code=403,
                    )

        try:
            result = ReconciliationService.reconcile(
                proposal_id=proposal_id,
                resolution=resolution,
                actor=actor_ctx,
                evidence_note=evidence_note,
                execute=execute_flag,
                idempotency_key=request.headers.get('Idempotency-Key') or payload.get('idempotency_key'),
            )
        except ProposalNotFoundError as exc:
            return api_error(code="NOT_FOUND", message=str(exc), status_code=404)
        except InsufficientEvidenceError as exc:
            return api_error(code="INSUFFICIENT_EVIDENCE", message=str(exc), status_code=400)
        except InvalidStateError as exc:
            return api_error(code="INVALID_STATE", message=str(exc), status_code=400)
        except ReconciliationPermissionError as exc:
            return api_error(code="FORBIDDEN", message=str(exc), status_code=403)
        except ReconciliationConflictError as exc:
            return api_error(code="RECONCILIATION_CONFLICT", message=str(exc), status_code=409)
        except ValueError as exc:
            return api_error(code="INVALID_RESOLUTION", message=str(exc), status_code=400)

        return api_success(data=result, meta={"audit_logged": True})


@method_decorator(require_governance_cockpit, name='dispatch')
class GovernanceReconciliationView(View):
    """
    POST /api/v1/governance/<uuid:proposal_id>/reconcile
    Backward-compatible Phase 03/04/05 endpoint to reconcile proposals/runs in NEEDS_ATTENTION (INVAR-05).
    """

    def post(self, request, proposal_id, *args, **kwargs):
        if not request.user.is_authenticated:
            return api_error(
                code="AUTHENTICATION_REQUIRED",
                message="User must be authenticated",
                status_code=401,
            )

        payload, error_response = _parse_json_body(request)
        if error_response:
            return error_response

        actor_context = ActorContext.from_user(request.user)
        if not (actor_context.is_superuser or actor_context.is_manager or actor_context.is_chief):
            return api_error(
                code="FORBIDDEN",
                message="Only Administrators and Managers are authorized to reconcile proposals",
                status_code=403,
            )

        proposal = ActionProposal.objects.filter(id=proposal_id).select_related('run').first()
        if not proposal:
            return api_error(
                code="NOT_FOUND",
                message=f"ActionProposal with id '{proposal_id}' not found",
                status_code=404,
            )

        # Cross-department isolation check if department is assigned
        if not is_admin(actor_context):
            prop_dept_id = resolve_proposal_department_id(proposal)
            if prop_dept_id is not None and actor_context.department_id != prop_dept_id:
                return api_error(
                    code="FORBIDDEN",
                    message="Cross-department reconciliation denied (PERM-02)",
                    status_code=403,
                )

        decision = getattr(proposal, 'policy_decision', None)
        if decision is None:
            decision = proposal.policy_decisions.order_by('-decided_at').first()

        is_needs_attention = (
            proposal.run.status == RunStatus.NEEDS_ATTENTION
            or (decision and decision.verdict == PolicyVerdict.NEEDS_ATTENTION)
        )

        if not is_needs_attention:
            return api_error(
                code="INVALID_STATE",
                message=f"Proposal run is in state '{proposal.run.status}'. Only runs/proposals in 'NEEDS_ATTENTION' can be reconciled.",
                details={"current_status": proposal.status, "run_status": proposal.run.status},
                status_code=400,
            )

        resolution = payload.get('resolution')
        evidence_note = str(payload.get('evidence_note', '')).strip()

        if resolution not in VALID_RESOLUTIONS:
            return api_error(
                code="INVALID_RESOLUTION",
                message=f"Resolution must be one of {list(VALID_RESOLUTIONS.keys())}",
                status_code=400,
            )

        if not evidence_note or len(evidence_note) < 10:
            return api_error(
                code="INSUFFICIENT_EVIDENCE",
                message="An audit evidence note of at least 10 characters is mandatory for manual reconciliation (INVAR-05)",
                status_code=400,
            )

        target_status = VALID_RESOLUTIONS[resolution]

        with transaction.atomic():
            proposal.status = target_status
            proposal.reconciliation_note = evidence_note
            proposal.save(update_fields=['status', 'reconciliation_note'])

            run = proposal.run
            if resolution == 'OVERRIDE_APPROVE':
                run.status = RunStatus.POLICY_CHECKED
            elif resolution == 'OVERRIDE_REJECT':
                run.status = RunStatus.BLOCKED
            else:
                run.status = RunStatus.CANCELLED
            run.save(update_fields=['status', 'updated_at'])

            OutboxEvent.objects.create(
                business_key=f"reconcile:{proposal.id}",
                event_type="governance.proposal_reconciled",
                payload={
                    "proposal_id": str(proposal.id),
                    "run_id": str(proposal.run_id),
                    "resolution": resolution,
                    "target_status": target_status,
                    "reconciled_by": request.user.username,
                    "evidence_note": evidence_note,
                },
                redaction_class="STRICT_PII",
                status=OutboxStatus.PENDING,
            )

        return api_success(
            data={
                "proposal_id": str(proposal.id),
                "resolution": resolution,
                "status": proposal.status,
                "run_status": run.status,
                "reconciled_by": request.user.username,
            },
            meta={"audit_logged": True},
        )


@method_decorator(require_governance_cockpit, name='dispatch')
class GovernanceReleaseActionView(View):
    """
    POST /api/v1/governance/releases/<uuid:release_id>/<str:action>
    Atomically activates or revokes an AgentRelease via ReleaseControlService CAS.
    Restricted to Superoperator and Superuser.
    """

    def post(self, request, release_id, action, *args, **kwargs):
        if not request.user.is_authenticated:
            return api_error(
                code="AUTHENTICATION_REQUIRED",
                message="User must be authenticated",
                status_code=401,
            )

        payload, error_response = _parse_json_body(request)
        if error_response:
            return error_response

        action_lower = str(action).lower().strip()
        if action_lower not in ('activate', 'revoke'):
            return api_error(
                code="INVALID_ACTION",
                message=f"Unsupported release action '{action}'. Must be 'activate' or 'revoke'.",
                status_code=400,
            )

        expected_version = str(payload.get('expected_version', '')).strip()
        if not expected_version:
            return api_error(
                code="VALIDATION_ERROR",
                message="Field 'expected_version' is required for CAS release control",
                status_code=400,
            )

        actor_ctx = ActorContext.from_user(request.user)

        try:
            if action_lower == 'activate':
                result = ReleaseControlService.activate_release(
                    release_id=release_id,
                    expected_version=expected_version,
                    actor=actor_ctx,
                )
            else:
                result = ReleaseControlService.revoke_release(
                    release_id=release_id,
                    expected_version=expected_version,
                    actor=actor_ctx,
                )
        except ReleasePermissionError as exc:
            return api_error(code="FORBIDDEN", message=str(exc), status_code=403)
        except ReleaseNotFoundError as exc:
            return api_error(code="NOT_FOUND", message=str(exc), status_code=404)
        except StaleVersionError as exc:
            return api_error(code="VERSION_CONFLICT", message=str(exc), status_code=409)
        except CannotRevokeOnlyActiveReleaseError as exc:
            return api_error(code="CANNOT_REVOKE_ONLY_ACTIVE", message=str(exc), status_code=400)

        return api_success(data=result, status_code=200)


@method_decorator(require_governance_cockpit, name='dispatch')
class GovernanceKnowledgePointerSwapView(View):
    """
    POST /api/v1/governance/knowledge-pointers/swap
    Performs atomic Blue/Green CAS slot swap on KnowledgeActivePointer via ReleaseControlService.
    Restricted to Superoperator and Superuser.
    """

    def post(self, request, *args, **kwargs):
        if not request.user.is_authenticated:
            return api_error(
                code="AUTHENTICATION_REQUIRED",
                message="User must be authenticated",
                status_code=401,
            )

        payload, error_response = _parse_json_body(request)
        if error_response:
            return error_response

        scope = str(payload.get('scope', '')).strip()
        slot = str(payload.get('slot', '')).strip().upper()
        version_token = str(
            payload.get('version_token') or payload.get('expected_version_token') or ''
        ).strip()
        target_run_id = payload.get('target_run_id')

        if not scope or not slot or not version_token:
            return api_error(
                code="VALIDATION_ERROR",
                message="Fields 'scope', 'slot', and 'version_token' are required",
                status_code=400,
            )

        actor_ctx = ActorContext.from_user(request.user)

        try:
            result = ReleaseControlService.update_knowledge_pointer(
                scope=scope,
                slot=slot,
                version_token=version_token,
                target_run_id=target_run_id,
                actor=actor_ctx,
            )
        except ReleasePermissionError as exc:
            return api_error(code="FORBIDDEN", message=str(exc), status_code=403)
        except (KnowledgePointerNotFoundError, KnowledgeRunNotFoundError) as exc:
            return api_error(code="NOT_FOUND", message=str(exc), status_code=404)
        except VersionTokenMismatchError as exc:
            return api_error(code="VERSION_CONFLICT", message=str(exc), status_code=409)
        except ValueError as exc:
            return api_error(code="VALIDATION_ERROR", message=str(exc), status_code=400)

        return api_success(data=result, status_code=200)
