import json
from django.db import transaction
from django.utils.decorators import method_decorator
from django.views import View

from agent_runtime.api.envelope import api_error, api_success
from agent_runtime.kill_switch import require_control_plane
from agent_runtime.models import (
    ActionProposal,
    OutboxEvent,
    OutboxStatus,
    PolicyVerdict,
    ProposalStatus,
    RunStatus,
)
from agent_runtime.policy.actor_context import ActorContext


VALID_RESOLUTIONS = {
    'OVERRIDE_APPROVE': ProposalStatus.APPROVED,
    'OVERRIDE_REJECT': ProposalStatus.REJECTED,
    'FORCE_CANCEL': ProposalStatus.CANCELLED,
}


@method_decorator(require_control_plane, name='dispatch')
class GovernanceReconciliationView(View):
    """
    POST /api/v1/governance/<uuid:proposal_id>/reconcile
    Admin/Manager-only endpoint to reconcile proposals/runs in NEEDS_ATTENTION (INVAR-05).
    Requires explicit human evidence note to prevent arbitrary unblocking.
    """

    def post(self, request, proposal_id, *args, **kwargs):
        if not request.user.is_authenticated:
            return api_error(
                code="AUTHENTICATION_REQUIRED",
                message="User must be authenticated",
                status_code=401
            )

        actor_context = ActorContext.from_user(request.user)
        if not (actor_context.is_superuser or actor_context.is_manager):
            return api_error(
                code="FORBIDDEN",
                message="Only Administrators and Managers are authorized to reconcile proposals",
                status_code=403
            )

        proposal = ActionProposal.objects.filter(id=proposal_id).select_related('run').first()
        if not proposal:
            return api_error(
                code="NOT_FOUND",
                message=f"ActionProposal with id '{proposal_id}' not found",
                status_code=404
            )

        decision = getattr(proposal, 'policy_decision', None)
        is_needs_attention = (
            proposal.run.status == RunStatus.NEEDS_ATTENTION
            or (decision and decision.verdict == PolicyVerdict.NEEDS_ATTENTION)
        )

        if not is_needs_attention:
            return api_error(
                code="INVALID_STATE",
                message=f"Proposal run is in state '{proposal.run.status}'. Only runs/proposals in 'NEEDS_ATTENTION' can be reconciled.",
                details={"current_status": proposal.status, "run_status": proposal.run.status},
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

        resolution = payload.get('resolution')
        evidence_note = payload.get('evidence_note', '').strip()

        if resolution not in VALID_RESOLUTIONS:
            return api_error(
                code="INVALID_RESOLUTION",
                message=f"Resolution must be one of {list(VALID_RESOLUTIONS.keys())}",
                status_code=400
            )

        if not evidence_note or len(evidence_note) < 10:
            return api_error(
                code="INSUFFICIENT_EVIDENCE",
                message="An audit evidence note of at least 10 characters is mandatory for manual reconciliation (INVAR-05)",
                status_code=400
            )

        target_status = VALID_RESOLUTIONS[resolution]

        with transaction.atomic():
            proposal.status = target_status
            proposal.save(update_fields=['status'])

            # Update run state accordingly
            run = proposal.run
            if resolution == 'OVERRIDE_APPROVE':
                run.status = RunStatus.POLICY_CHECKED
            elif resolution == 'OVERRIDE_REJECT':
                run.status = RunStatus.BLOCKED
            else:
                run.status = RunStatus.CANCELLED
            run.save(update_fields=['status', 'updated_at'])

            # Log OutboxEvent for governance audit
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
            meta={"audit_logged": True}
        )
