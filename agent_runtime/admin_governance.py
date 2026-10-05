"""
Governance Control Plane Admin for Phase 05 (WP2).
Extends ReadOnlyControlPlaneAdmin with custom staff/governance views for:
- Proposal Queue (queue_view)
- Proposal Detail & Side-by-Side Diff (detail_view)
- Atomic Approval (approve_view)
- Zero-Mutation Rejection (reject_view)
- Evidence-Based Reconciliation (reconcile_view)

Enforces Invariants:
- INVAR-P05-01: Atomic claiming via ApprovalService / RejectionService / ReconciliationService
- INVAR-P05-02: Zero-Client Authority (100% server-derived ActorContext, HTTP 400 on client authority keys)
- INVAR-P05-04: Zero Domain Mutation on Reject
- INVAR-P05-05: No Blind Retry on NEEDS_ATTENTION (Reconcile with evidence_note >= 10 chars only)
- INVAR-P05-06: ACL Projection & Redaction via GovernanceProjectionService & DiffService
"""

import functools
import json
from typing import Any, Dict, List, Optional

from django.contrib import messages
from django.core.paginator import Paginator
from django.http import (
    Http404,
    HttpResponse,
    HttpResponseBadRequest,
    HttpResponseForbidden,
    HttpResponseNotAllowed,
    HttpResponseRedirect,
)
from django.template.response import TemplateResponse
from django.urls import NoReverseMatch, path, reverse
from django.views.decorators.cache import never_cache

from agent_runtime.admin_base import ReadOnlyControlPlaneAdmin
from agent_runtime.kill_switch import is_governance_cockpit_enabled
from agent_runtime.models import (
    ActionProposal,
    PolicyVerdict,
    ProposalStatus,
    RunStatus,
)
from agent_runtime.policy.actor_context import ActorContext
from agent_runtime.services.approval import (
    ApprovalService,
    is_admin,
    is_chief,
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
from agent_runtime.ledger.exceptions import (
    AmbiguousExecutionError,
    ConflictError,
    LedgerError,
)
from agent_runtime.services.projection import GovernanceProjectionService, ProjectedProposal
from agent_runtime.services.reconciliation import (
    VALID_RESOLUTIONS,
    InsufficientEvidenceError,
    InvalidStateError,
    ProposalNotFoundError,
    ReconciliationConflictError,
    ReconciliationPermissionError,
    ReconciliationService,
)
from agent_runtime.services.redaction import RedactionService
from agent_runtime.services.rejection import RejectionService


FORBIDDEN_CLIENT_AUTHORITY_KEYS = frozenset({
    'actor',
    'actor_id',
    'user',
    'user_id',
    'department',
    'department_id',
    'is_superuser',
    'is_chief',
    'is_superoperator',
    'is_manager',
    'is_operator',
    'risk_tier',
    'risk_level',
    'roles',
    'groups',
    'permissions',
})


def find_forbidden_client_key(mapping: Any, allowed_keys=()) -> Optional[str]:
    """
    Detect if a request payload or query dict attempts to supply server-derived
    authority attributes (INVAR-P05-02).
    """
    if not isinstance(mapping, dict) and not hasattr(mapping, 'keys'):
        return None
    allowed_set = {str(k).lower() for k in allowed_keys} if allowed_keys else set()
    for key in mapping.keys():
        key_lower = str(key).lower()
        if key_lower in FORBIDDEN_CLIENT_AUTHORITY_KEYS and key_lower not in allowed_set:
            return str(key)
    return None


def has_governance_role(actor: ActorContext) -> bool:
    """Return True if the actor holds a recognized governance or operator role."""
    return bool(
        is_admin(actor)
        or is_chief(actor)
        or actor.is_manager
        or actor.is_operator
    )


class GovernanceControlPlaneAdmin(ReadOnlyControlPlaneAdmin):
    """
    Phase 05 Governance Control Plane Admin.
    Preserves ReadOnlyControlPlaneAdmin restrictions on default ModelAdmin CRUD routes
    while exposing dedicated, ACL-projected Governance Cockpit routes.
    """

    queue_template_name = 'admin/agent_runtime/actionproposal/queue.html'
    detail_template_name = 'admin/agent_runtime/actionproposal/detail.html'
    queue_per_page = 20

    def _wrap_governance_view(self, view_func):
        """
        Wraps custom governance views with admin_site.admin_view while allowing
        authenticated governance actors (Chiefs, Superoperators, Managers) to receive
        deterministic 200/403 responses instead of login redirects in test/runtime contexts.
        """
        admin_wrapped = self.admin_site.admin_view(view_func)

        @functools.wraps(view_func)
        @never_cache
        def wrapped(request, *args, **kwargs):
            request.current_app = self.admin_site.name
            if not getattr(request.user, 'is_authenticated', False):
                return admin_wrapped(request, *args, **kwargs)

            actor = ActorContext.from_user(request.user)
            if not has_governance_role(actor):
                return HttpResponseForbidden(
                    "FORBIDDEN: User does not hold a valid governance role."
                )

            if getattr(request.user, 'is_staff', False) and self.admin_site.has_permission(request):
                return admin_wrapped(request, *args, **kwargs)

            return view_func(request, *args, **kwargs)

        return wrapped

    def get_urls(self):
        urls = super().get_urls()
        custom_urls = [
            path(
                'queue/',
                self._wrap_governance_view(self.queue_view),
                name='agent_runtime_actionproposal_queue',
            ),
            path(
                'governance-queue/',
                self._wrap_governance_view(self.queue_view),
                name='agent_runtime_proposal_queue',
            ),
            path(
                '<uuid:proposal_id>/detail/',
                self._wrap_governance_view(self.detail_view),
                name='agent_runtime_actionproposal_detail',
            ),
            path(
                '<uuid:proposal_id>/governance/',
                self._wrap_governance_view(self.detail_view),
                name='agent_runtime_proposal_detail',
            ),
            path(
                '<uuid:proposal_id>/approve/',
                self._wrap_governance_view(self.approve_view),
                name='agent_runtime_actionproposal_approve',
            ),
            path(
                '<uuid:proposal_id>/governance-approve/',
                self._wrap_governance_view(self.approve_view),
                name='agent_runtime_proposal_approve',
            ),
            path(
                '<uuid:proposal_id>/reject/',
                self._wrap_governance_view(self.reject_view),
                name='agent_runtime_actionproposal_reject',
            ),
            path(
                '<uuid:proposal_id>/governance-reject/',
                self._wrap_governance_view(self.reject_view),
                name='agent_runtime_proposal_reject',
            ),
            path(
                '<uuid:proposal_id>/reconcile/',
                self._wrap_governance_view(self.reconcile_view),
                name='agent_runtime_actionproposal_reconcile',
            ),
            path(
                '<uuid:proposal_id>/governance-reconcile/',
                self._wrap_governance_view(self.reconcile_view),
                name='agent_runtime_proposal_reconcile',
            ),
        ]
        return custom_urls + urls

    def _reverse_admin_url(self, route_name: str, *args) -> str:
        """Reverse a named admin URL on the current AdminSite with fallback to default admin."""
        for site_namespace in (self.admin_site.name, 'admin', 'site'):
            try:
                return reverse(f"{site_namespace}:{route_name}", args=args)
            except NoReverseMatch:
                continue
        return '#'

    def _extract_request_payload(self, request) -> Dict[str, Any]:
        """Extract request data from POST form or JSON body."""
        payload: Dict[str, Any] = {}
        if request.POST:
            for k, v in request.POST.items():
                if k != 'csrfmiddlewaretoken':
                    payload[k] = v
        elif request.body:
            try:
                body_str = request.body.decode('utf-8')
                parsed = json.loads(body_str) if body_str else {}
                if isinstance(parsed, dict):
                    payload.update(parsed)
            except (UnicodeDecodeError, json.JSONDecodeError):
                pass
        return payload

    @staticmethod
    def _resolve_department_display(proposal: ActionProposal) -> str:
        """Return human-readable department name for a proposal."""
        if proposal.run and proposal.run.department:
            return proposal.run.department.name
        if proposal.target and hasattr(proposal.target, 'department') and proposal.target.department:
            return proposal.target.department.name
        dept_id = resolve_proposal_department_id(proposal)
        if dept_id is not None:
            return f"Dept #{dept_id}"
        return "Global"

    @staticmethod
    def _matches_tab(proposal: ActionProposal, tab: str, actor: ActorContext) -> bool:
        """Filter logic for queue preset tabs."""
        latest_decision = proposal.policy_decisions.order_by('-decided_at').first()
        latest_verdict = latest_decision.verdict if latest_decision else None
        run_status = proposal.run.status if proposal.run else None
        is_terminal_proposal = proposal.status in (
            ProposalStatus.EXECUTED,
            ProposalStatus.REJECTED,
            ProposalStatus.CANCELLED,
            ProposalStatus.EXPIRED,
        )

        is_needs_attn = (
            proposal.status == 'NEEDS_ATTENTION'
            or (
                not is_terminal_proposal
                and (
                    run_status == RunStatus.NEEDS_ATTENTION
                    or latest_verdict == PolicyVerdict.NEEDS_ATTENTION
                )
            )
        )
        is_blocked = (
            proposal.status == ProposalStatus.REJECTED
            or latest_verdict == PolicyVerdict.BLOCKED
            or (not is_terminal_proposal and run_status == RunStatus.BLOCKED)
        )

        if tab == 'WAITING_HUMAN':
            return (
                proposal.status == ProposalStatus.PROPOSED
                and not is_needs_attn
                and not is_blocked
            )
        if tab == 'BLOCKED':
            return is_blocked
        if tab == 'NEEDS_ATTENTION':
            return is_needs_attn
        if tab in ('MY_APPROVALS', 'MY-APPROVALS'):
            return (
                proposal.approved_by_id == actor.user_id
                or proposal.claimed_by_id == actor.user_id
                or proposal.rejected_by_id == actor.user_id
            )
        return True  # 'ALL'

    def queue_view(self, request) -> HttpResponse:
        """
        GET /admin/agent_runtime/actionproposal/queue/
        Renders the ACL-projected, PII-redacted Proposal Queue with preset tabs
        and 20-items/page deterministic pagination.
        """
        forbidden_key = find_forbidden_client_key(request.GET, allowed_keys=('risk_tier',))
        if forbidden_key:
            return HttpResponseBadRequest(
                f"VALIDATION_ERROR: Server-derived authority violation: "
                f"field '{forbidden_key}' cannot be supplied by client (INVAR-P05-02)."
            )

        actor = ActorContext.from_user(request.user)
        if not has_governance_role(actor):
            return HttpResponseForbidden("FORBIDDEN: Insufficient permissions.")

        base_qs = (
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

        # Department isolation (PERM-02 / INVAR-P05-06)
        scoped_proposals: List[ActionProposal] = []
        for prop in base_qs:
            if is_admin(actor):
                scoped_proposals.append(prop)
            else:
                prop_dept_id = resolve_proposal_department_id(prop)
                if actor.department_id is not None and prop_dept_id == actor.department_id:
                    scoped_proposals.append(prop)

        # Compute tab counts across department-scoped proposals
        tab_counts = {
            'ALL': len(scoped_proposals),
            'WAITING_HUMAN': sum(
                1 for p in scoped_proposals if self._matches_tab(p, 'WAITING_HUMAN', actor)
            ),
            'BLOCKED': sum(
                1 for p in scoped_proposals if self._matches_tab(p, 'BLOCKED', actor)
            ),
            'NEEDS_ATTENTION': sum(
                1 for p in scoped_proposals if self._matches_tab(p, 'NEEDS_ATTENTION', actor)
            ),
            'MY_APPROVALS': sum(
                1 for p in scoped_proposals if self._matches_tab(p, 'MY_APPROVALS', actor)
            ),
        }

        current_tab = request.GET.get('tab', 'ALL').upper().strip()
        if current_tab not in ('WAITING_HUMAN', 'BLOCKED', 'NEEDS_ATTENTION', 'MY_APPROVALS', 'ALL'):
            current_tab = 'ALL'

        status_filter = request.GET.get('status', '').upper().strip()
        risk_filter = request.GET.get('risk_tier', '').upper().strip()
        search_query = request.GET.get('q', '').strip().lower()

        filtered_proposals: List[ActionProposal] = []
        for prop in scoped_proposals:
            if not self._matches_tab(prop, current_tab, actor):
                continue
            if status_filter:
                if status_filter == 'NEEDS_ATTENTION':
                    if not self._matches_tab(prop, 'NEEDS_ATTENTION', actor):
                        continue
                elif status_filter == 'WAITING_HUMAN':
                    if not self._matches_tab(prop, 'WAITING_HUMAN', actor):
                        continue
                elif prop.status != status_filter and (not prop.run or prop.run.status != status_filter):
                    continue
            if risk_filter and prop.risk_tier != risk_filter:
                continue
            if search_query:
                haystack = f"{prop.id} {prop.run_id} {prop.action_key} {prop.tool_call_id}".lower()
                if search_query not in haystack:
                    continue
            filtered_proposals.append(prop)

        paginator = Paginator(filtered_proposals, self.queue_per_page)
        page_number = request.GET.get('page', 1)
        page_obj = paginator.get_page(page_number)

        # INVAR-P05-06: Project ONLY current page records via GovernanceProjectionService
        raw_page_items: List[ActionProposal] = list(page_obj.object_list)
        projected_items: List[ProjectedProposal] = GovernanceProjectionService.project_queryset(
            raw_page_items,
            actor,
        )

        cockpit_enabled = is_governance_cockpit_enabled()
        raw_by_id = {str(p.id): p for p in raw_page_items}

        for proj in projected_items:
            raw_prop = raw_by_id.get(proj.id)
            proj.department_display = (
                self._resolve_department_display(raw_prop) if raw_prop else "Global"
            )
            proj.run_status = raw_prop.run.status if (raw_prop and raw_prop.run) else ""
            proj.id_short = proj.id[:8]
            proj.run_id_short = proj.run_id[:8] if proj.run_id else "—"
            proj.detail_url = self._reverse_admin_url(
                'agent_runtime_actionproposal_detail', proj.id
            )
            proj.approve_url = self._reverse_admin_url(
                'agent_runtime_actionproposal_approve', proj.id
            )
            proj.reject_url = self._reverse_admin_url(
                'agent_runtime_actionproposal_reject', proj.id
            )
            proj.reconcile_url = self._reverse_admin_url(
                'agent_runtime_actionproposal_reconcile', proj.id
            )

        # Replace page_obj.object_list with projected items so no raw QuerySet/Model leaks
        page_obj.object_list = projected_items

        context = {
            **self.admin_site.each_context(request),
            'title': 'AI Governance Cockpit — Proposal Queue',
            'subtitle': 'Human-in-the-Loop Approval, Audit & Reconciliation',
            'opts': self.model._meta,
            'cockpit_enabled': cockpit_enabled,
            'proposals': projected_items,
            'page_obj': page_obj,
            'paginator': paginator,
            'current_tab': current_tab,
            'tab_counts': tab_counts,
            'status_filter': status_filter,
            'risk_filter': risk_filter,
            'search_query': request.GET.get('q', '').strip(),
            'queue_url': self._reverse_admin_url('agent_runtime_actionproposal_queue'),
            'actor_username': actor.username,
            'actor_role': (
                'Superuser' if actor.is_superuser
                else 'Superoperator' if actor.is_superoperator
                else 'Chief' if actor.is_chief
                else 'Manager' if actor.is_manager
                else 'Operator'
            ),
            'actor_department_id': actor.department_id,
        }
        return TemplateResponse(request, self.queue_template_name, context)

    def _build_audit_timeline(
        self,
        proposal: ActionProposal,
        projected: ProjectedProposal,
        actor: ActorContext,
    ) -> List[Dict[str, Any]]:
        """Construct chronological audit timeline with redacted notes."""
        timeline: List[Dict[str, Any]] = []
        is_adm = is_admin(actor)

        actor_name = (
            proposal.run.actor.username
            if (proposal.run and proposal.run.actor)
            else "system"
        )
        timeline.append({
            'step': 'CREATED',
            'title': 'Proposal Created',
            'timestamp': proposal.created_at,
            'actor': actor_name,
            'badge': proposal.risk_tier,
            'detail': f"Action '{proposal.action_key}' proposed (tool_call_id: {proposal.tool_call_id}).",
        })

        for decision in proposal.policy_decisions.order_by('decided_at'):
            timeline.append({
                'step': 'POLICY_DECISION',
                'title': f"Policy Decision: {decision.verdict}",
                'timestamp': decision.decided_at,
                'actor': decision.evaluator_version or 'PolicyEvaluator',
                'badge': decision.verdict,
                'detail': f"Reason code: {decision.reason_code} (Policy v{decision.policy_version}).",
            })

        if proposal.claimed_at:
            timeline.append({
                'step': 'CLAIMED',
                'title': 'Atomically Claimed',
                'timestamp': proposal.claimed_at,
                'actor': projected.claimed_by_username or '—',
                'badge': 'CLAIMED',
                'detail': f"Revision locked at v{proposal.revision}.",
            })

        if proposal.status in (ProposalStatus.APPROVED, ProposalStatus.EXECUTED) and projected.approved_by_username:
            timeline.append({
                'step': 'APPROVED',
                'title': 'Proposal Approved',
                'timestamp': proposal.resolved_at or proposal.claimed_at or proposal.created_at,
                'actor': projected.approved_by_username,
                'badge': 'APPROVED',
                'detail': 'Human approval recorded in control plane.',
            })

        if proposal.status == ProposalStatus.REJECTED:
            reason_display = projected.rejection_reason
            if not is_adm and isinstance(reason_display, str):
                reason_display = RedactionService.redact_text(reason_display)
            timeline.append({
                'step': 'REJECTED',
                'title': 'Proposal Rejected (Zero Domain Mutation)',
                'timestamp': proposal.resolved_at or proposal.created_at,
                'actor': projected.rejected_by_username or '—',
                'badge': 'REJECTED',
                'detail': f"Reason: {reason_display or '—'}",
            })

        if proposal.reconciliation_note:
            note_display = projected.reconciliation_note
            if not is_adm and isinstance(note_display, str):
                note_display = RedactionService.redact_text(note_display)
            timeline.append({
                'step': 'RECONCILED',
                'title': 'Manual Reconciliation Completed',
                'timestamp': proposal.resolved_at or proposal.created_at,
                'actor': projected.approved_by_username or projected.rejected_by_username or 'Admin',
                'badge': 'RECONCILED',
                'detail': f"Audit Evidence: {note_display}",
            })

        if proposal.run:
            invocations = proposal.run.tool_invocations.filter(
                tool_call_id=proposal.tool_call_id
            ).order_by('created_at')
            for inv in invocations:
                hash_short = inv.result_payload_hash[:12] if inv.result_payload_hash else '—'
                timeline.append({
                    'step': 'EXECUTED',
                    'title': f"Ledger Execution: {inv.status}",
                    'timestamp': inv.completed_at or inv.created_at,
                    'actor': 'ExecutionLedger',
                    'badge': inv.status,
                    'detail': f"Command '{inv.command_name}' recorded (hash: {hash_short}).",
                })

        return timeline

    def detail_view(
        self,
        request,
        proposal_id,
        error_banner: Optional[str] = None,
        status_code: int = 200,
    ) -> HttpResponse:
        """
        GET /admin/agent_runtime/actionproposal/<uuid:proposal_id>/detail/
        Renders the projected proposal detail, 2-column side-by-side Diff Viewer,
        audit timeline, and governance action controls.
        """
        if error_banner is None:
            forbidden_key = find_forbidden_client_key(request.GET)
            if forbidden_key:
                return HttpResponseBadRequest(
                    f"VALIDATION_ERROR: Server-derived authority violation: "
                    f"field '{forbidden_key}' cannot be supplied by client (INVAR-P05-02)."
                )

        actor = ActorContext.from_user(request.user)
        if not has_governance_role(actor):
            return HttpResponseForbidden("FORBIDDEN: Insufficient permissions.")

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
            raise Http404(f"ActionProposal '{proposal_id}' does not exist.")

        # Enforce Cross-Department Isolation (PERM-02 / INVAR-P05-06)
        if not is_admin(actor):
            prop_dept_id = resolve_proposal_department_id(proposal)
            if actor.department_id is None or prop_dept_id != actor.department_id:
                return HttpResponseForbidden(
                    "FORBIDDEN: Cross-department access denied (PERM-02)."
                )

        # INVAR-P05-06: Project through GovernanceProjectionService and DiffService
        projected = GovernanceProjectionService.project_proposal(proposal, actor)
        proposal_diff = DiffService.compute_proposal_diff(proposal, actor)
        audit_timeline = self._build_audit_timeline(proposal, projected, actor)

        cockpit_enabled = is_governance_cockpit_enabled()
        run_status = proposal.run.status if proposal.run else ""
        is_terminal_proposal = projected.status in (
            ProposalStatus.EXECUTED,
            ProposalStatus.REJECTED,
            ProposalStatus.CANCELLED,
            ProposalStatus.EXPIRED,
        )
        is_needs_attention = (
            projected.status == 'NEEDS_ATTENTION'
            or (
                not is_terminal_proposal
                and (
                    run_status == RunStatus.NEEDS_ATTENTION
                    or projected.policy_verdict == PolicyVerdict.NEEDS_ATTENTION
                )
            )
        )

        # Deep links
        run_admin_url = None
        if proposal.run_id:
            resolved_run_url = self._reverse_admin_url(
                'agent_runtime_agentrun_change', proposal.run_id
            )
            run_admin_url = resolved_run_url if resolved_run_url != '#' else None

        target_admin_url = None
        if proposal.target_content_type and proposal.target_object_id:
            ct = proposal.target_content_type
            for ns in (self.admin_site.name, 'admin', 'site'):
                try:
                    target_admin_url = reverse(
                        f"{ns}:{ct.app_label}_{ct.model}_change",
                        args=[proposal.target_object_id],
                    )
                    break
                except NoReverseMatch:
                    continue

        context = {
            **self.admin_site.each_context(request),
            'title': f"Proposal Governance — {projected.action_key}",
            'subtitle': f"Proposal ID: {projected.id}",
            'opts': self.model._meta,
            'cockpit_enabled': cockpit_enabled,
            'governance_error_banner': error_banner,
            'proposal': projected,
            'diff': proposal_diff,
            'diff_fields': proposal_diff.fields,
            'audit_timeline': audit_timeline,
            'run_status': run_status,
            'is_needs_attention': is_needs_attention,
            'department_display': self._resolve_department_display(proposal),
            'release_version': (
                proposal.run.release.version
                if (proposal.run and proposal.run.release)
                else '—'
            ),
            'run_admin_url': run_admin_url,
            'target_admin_url': target_admin_url,
            'queue_url': self._reverse_admin_url('agent_runtime_actionproposal_queue'),
            'approve_url': self._reverse_admin_url(
                'agent_runtime_actionproposal_approve', projected.id
            ),
            'reject_url': self._reverse_admin_url(
                'agent_runtime_actionproposal_reject', projected.id
            ),
            'reconcile_url': self._reverse_admin_url(
                'agent_runtime_actionproposal_reconcile', projected.id
            ),
            'valid_resolutions': sorted(VALID_RESOLUTIONS),
            'actor_username': actor.username,
            'actor_role': (
                'Superuser' if actor.is_superuser
                else 'Superoperator' if actor.is_superoperator
                else 'Chief' if actor.is_chief
                else 'Manager' if actor.is_manager
                else 'Operator'
            ),
        }
        return TemplateResponse(request, self.detail_template_name, context, status=status_code)

    def _render_mutation_error(
        self,
        request,
        proposal_id,
        error_text: str,
        status_code: int,
    ) -> HttpResponse:
        """
        Render the Governance Detail Cockpit with an inline error banner and
        matching HTTP status code (400/403/409), falling back to plain-text
        HttpResponse when the proposal does not exist or cross-dept access is denied.
        """
        if status_code != 404:
            try:
                resp = self.detail_view(
                    request,
                    proposal_id,
                    error_banner=error_text,
                    status_code=status_code,
                )
                if getattr(resp, 'status_code', None) == status_code and isinstance(resp, TemplateResponse):
                    return resp
            except Http404:
                pass
        return HttpResponse(error_text, status=status_code)

    def approve_view(self, request, proposal_id) -> HttpResponse:
        """
        POST /admin/agent_runtime/actionproposal/<uuid:proposal_id>/approve/
        Atomically claims and approves the proposal via ApprovalService (INVAR-P05-01).
        """
        if request.method != 'POST':
            return HttpResponseNotAllowed(['POST'])

        if not is_governance_cockpit_enabled():
            return HttpResponse(
                "KILL_SWITCH_ACTIVE: Governance Cockpit is currently disabled.",
                status=503,
            )

        payload = self._extract_request_payload(request)
        forbidden_key = find_forbidden_client_key(payload)
        if forbidden_key:
            return self._render_mutation_error(
                request,
                proposal_id,
                (
                    f"VALIDATION_ERROR: Server-derived authority violation: "
                    f"field '{forbidden_key}' cannot be supplied by client (INVAR-P05-02)."
                ),
                status_code=400,
            )

        actor = ActorContext.from_user(request.user)
        expected_revision_raw = payload.get('expected_revision')
        expected_revision: Optional[int] = None
        if expected_revision_raw not in (None, ''):
            try:
                expected_revision = int(expected_revision_raw)
            except (ValueError, TypeError):
                return self._render_mutation_error(
                    request,
                    proposal_id,
                    "VALIDATION_ERROR: expected_revision must be an integer.",
                    status_code=400,
                )

        idempotency_key = (
            request.headers.get('Idempotency-Key')
            or payload.get('idempotency_key')
        )

        try:
            ApprovalService.approve_proposal(
                proposal_id=proposal_id,
                actor=actor,
                expected_revision=expected_revision,
                idempotency_key=idempotency_key,
            )
        except (CrossDepartmentAccess, InsufficientPermission) as exc:
            return self._render_mutation_error(
                request, proposal_id, f"FORBIDDEN: {exc}", status_code=403
            )
        except (RevisionConflict, AlreadyClaimed, ConflictError) as exc:
            return self._render_mutation_error(
                request, proposal_id, f"CONFLICT: {exc}", status_code=409
            )
        except ProposalNotClaimable as exc:
            status_code = 404 if 'does not exist' in str(exc) else 400
            return self._render_mutation_error(
                request, proposal_id, f"INVALID_STATE: {exc}", status_code=status_code
            )
        except (AmbiguousExecutionError, LedgerError) as exc:
            if request.content_type == 'application/json' or request.headers.get('accept') == 'application/json':
                return HttpResponse(f"DOMAIN_EXECUTION_ERROR: {exc}", status=422)
            messages.error(request, f"Không thể thực thi lệnh nghiệp vụ: {exc}")
            return HttpResponseRedirect(
                self._reverse_admin_url('agent_runtime_actionproposal_detail', proposal_id)
            )

        messages.success(request, f"Proposal {proposal_id} approved and executed atomically.")
        return HttpResponseRedirect(
            self._reverse_admin_url('agent_runtime_actionproposal_detail', proposal_id)
        )

    def reject_view(self, request, proposal_id) -> HttpResponse:
        """
        POST /admin/agent_runtime/actionproposal/<uuid:proposal_id>/reject/
        Atomically rejects the proposal via RejectionService with Zero Domain Mutation (INVAR-P05-04).
        """
        if request.method != 'POST':
            return HttpResponseNotAllowed(['POST'])

        if not is_governance_cockpit_enabled():
            return HttpResponse(
                "KILL_SWITCH_ACTIVE: Governance Cockpit is currently disabled.",
                status=503,
            )

        payload = self._extract_request_payload(request)
        forbidden_key = find_forbidden_client_key(payload)
        if forbidden_key:
            return self._render_mutation_error(
                request,
                proposal_id,
                (
                    f"VALIDATION_ERROR: Server-derived authority violation: "
                    f"field '{forbidden_key}' cannot be supplied by client (INVAR-P05-02)."
                ),
                status_code=400,
            )

        actor = ActorContext.from_user(request.user)
        rejection_reason = str(
            payload.get('rejection_reason') or payload.get('reason') or ''
        ).strip()

        expected_revision_raw = payload.get('expected_revision')
        expected_revision: Optional[int] = None
        if expected_revision_raw not in (None, ''):
            try:
                expected_revision = int(expected_revision_raw)
            except (ValueError, TypeError):
                return self._render_mutation_error(
                    request,
                    proposal_id,
                    "VALIDATION_ERROR: expected_revision must be an integer.",
                    status_code=400,
                )

        try:
            RejectionService.reject_proposal(
                proposal_id=proposal_id,
                actor=actor,
                rejection_reason=rejection_reason,
                expected_revision=expected_revision,
            )
        except InvalidRejectionReason as exc:
            return self._render_mutation_error(
                request, proposal_id, f"INVALID_REJECTION_REASON: {exc}", status_code=400
            )
        except (CrossDepartmentAccess, InsufficientPermission) as exc:
            return self._render_mutation_error(
                request, proposal_id, f"FORBIDDEN: {exc}", status_code=403
            )
        except RevisionConflict as exc:
            return self._render_mutation_error(
                request, proposal_id, f"CONFLICT: {exc}", status_code=409
            )
        except ProposalNotClaimable as exc:
            status_code = 404 if 'does not exist' in str(exc) else 400
            return self._render_mutation_error(
                request, proposal_id, f"INVALID_STATE: {exc}", status_code=status_code
            )

        messages.success(
            request,
            f"Proposal {proposal_id} rejected (Zero CRM domain mutations).",
        )
        return HttpResponseRedirect(
            self._reverse_admin_url('agent_runtime_actionproposal_detail', proposal_id)
        )

    def reconcile_view(self, request, proposal_id) -> HttpResponse:
        """
        POST /admin/agent_runtime/actionproposal/<uuid:proposal_id>/reconcile/
        Resolves NEEDS_ATTENTION proposals via ReconciliationService requiring evidence_note >= 10 chars (INVAR-P05-05).
        """
        if request.method != 'POST':
            return HttpResponseNotAllowed(['POST'])

        if not is_governance_cockpit_enabled():
            return HttpResponse(
                "KILL_SWITCH_ACTIVE: Governance Cockpit is currently disabled.",
                status=503,
            )

        payload = self._extract_request_payload(request)
        forbidden_key = find_forbidden_client_key(payload)
        if forbidden_key:
            return self._render_mutation_error(
                request,
                proposal_id,
                (
                    f"VALIDATION_ERROR: Server-derived authority violation: "
                    f"field '{forbidden_key}' cannot be supplied by client (INVAR-P05-02)."
                ),
                status_code=400,
            )

        actor = ActorContext.from_user(request.user)
        resolution = str(payload.get('resolution', '')).strip()
        evidence_note = str(payload.get('evidence_note', '')).strip()
        execute_flag = str(payload.get('execute', 'false')).lower() in ('true', '1', 'yes')

        # Enforce cross-department isolation for non-superusers (PERM-02)
        if not is_admin(actor):
            proposal_obj = ActionProposal.objects.select_related('run').filter(id=proposal_id).first()
            if proposal_obj:
                prop_dept_id = resolve_proposal_department_id(proposal_obj)
                if actor.department_id is None or (prop_dept_id is not None and prop_dept_id != actor.department_id):
                    return HttpResponseForbidden(
                        "FORBIDDEN: Cross-department reconciliation denied (PERM-02)."
                    )

        try:
            ReconciliationService.reconcile(
                proposal_id=proposal_id,
                resolution=resolution,
                actor=actor,
                evidence_note=evidence_note,
                execute=execute_flag,
            )
        except ProposalNotFoundError as exc:
            return HttpResponse(f"NOT_FOUND: {exc}", status=404)
        except (InsufficientEvidenceError, InvalidStateError, ValueError) as exc:
            return self._render_mutation_error(
                request, proposal_id, f"VALIDATION_ERROR: {exc}", status_code=400
            )
        except ReconciliationPermissionError as exc:
            return self._render_mutation_error(
                request, proposal_id, f"FORBIDDEN: {exc}", status_code=403
            )
        except ReconciliationConflictError as exc:
            return self._render_mutation_error(
                request, proposal_id, f"CONFLICT: {exc}", status_code=409
            )

        messages.success(
            request,
            f"Proposal {proposal_id} reconciled with resolution '{resolution}'.",
        )
        return HttpResponseRedirect(
            self._reverse_admin_url('agent_runtime_actionproposal_detail', proposal_id)
        )
