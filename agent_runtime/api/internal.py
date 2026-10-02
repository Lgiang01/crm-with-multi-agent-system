import json
from django.db import transaction
from django.utils.decorators import method_decorator
from django.views import View

from agent_runtime.api.envelope import api_error, api_success
from agent_runtime.kill_switch import require_control_plane
from agent_runtime.models import (
    ActionProposal,
    AgentRun,
    OutboxEvent,
    OutboxStatus,
    PolicyVerdict,
    ProposalStatus,
    RiskTier,
    RunStatus,
)
from agent_runtime.policy.actor_context import ActorContext
from agent_runtime.policy.engine import PolicyEvaluator
from agent_runtime.policy.registry import static_action_registry


@method_decorator(require_control_plane, name='dispatch')
class SidecarProposalIngressView(View):
    """
    POST /internal/v1/agent-runs/<uuid:run_id>/proposal
    Dedicated internal boundary for LangGraph sidecar (INVAR-02).
    Sidecar does NOT connect to the CRM database directly; it submits proposals here.
    Automatically triggers Agent 0 Policy Engine (WP3) to evaluate the action.
    """

    def post(self, request, run_id, *args, **kwargs):
        run = AgentRun.objects.filter(id=run_id).select_related('actor').first()
        if not run:
            return api_error(
                code="NOT_FOUND",
                message=f"AgentRun with id '{run_id}' not found",
                status_code=404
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

        tool_call_id = payload.get('tool_call_id')
        action_key = payload.get('action_key')
        sanitized_input = payload.get('sanitized_input', {})
        expected_revision = payload.get('expected_revision')
        evidence_revision_ids = payload.get('evidence_revision_ids', [])

        if not tool_call_id or not action_key:
            return api_error(
                code="MISSING_FIELDS",
                message="Fields 'tool_call_id' and 'action_key' are strictly required",
                status_code=400
            )

        # Idempotency check: duplicate tool_call_id under same run
        existing_proposal = ActionProposal.objects.filter(
            run=run,
            tool_call_id=tool_call_id
        ).first()

        if existing_proposal:
            decision = getattr(existing_proposal, 'policy_decision', None)
            return api_success(
                data={
                    "proposal_id": str(existing_proposal.id),
                    "run_id": str(run.id),
                    "tool_call_id": existing_proposal.tool_call_id,
                    "action_key": existing_proposal.action_key,
                    "risk_tier": existing_proposal.risk_tier,
                    "status": existing_proposal.status,
                    "verdict": decision.verdict if decision else None,
                    "reason_code": decision.reason_code if decision else None,
                },
                meta={"replayed": True},
                status_code=200
            )

        # Lookup default risk tier from static registry
        action_def = static_action_registry.get(action_key)
        risk_tier = payload.get('risk_tier') or (
            action_def.risk_tier.value if action_def else RiskTier.HIGH.value
        )

        actor_context = ActorContext.from_user(run.actor)

        with transaction.atomic():
            proposal = ActionProposal.objects.create(
                run=run,
                tool_call_id=tool_call_id,
                action_key=action_key,
                risk_tier=risk_tier,
                sanitized_input=sanitized_input,
                target_revision=expected_revision or '',
                evidence_revision_ids=evidence_revision_ids,
                status=ProposalStatus.PROPOSED
            )

            # Trigger Agent 0 Policy Engine
            decision = PolicyEvaluator.evaluate(proposal=proposal, actor=actor_context)

            # Map PolicyVerdict to ProposalStatus & RunStatus
            if decision.verdict == PolicyVerdict.ALLOW_BOUNDED:
                proposal.status = ProposalStatus.APPROVED
                run.status = RunStatus.POLICY_CHECKED
            elif decision.verdict == PolicyVerdict.REQUIRE_APPROVAL:
                proposal.status = ProposalStatus.PROPOSED
                run.status = RunStatus.WAITING_HUMAN
            elif decision.verdict == PolicyVerdict.BLOCKED:
                proposal.status = ProposalStatus.REJECTED
                run.status = RunStatus.BLOCKED
            else:
                proposal.status = ProposalStatus.PROPOSED
                run.status = RunStatus.NEEDS_ATTENTION

            proposal.save(update_fields=['status'])
            run.save(update_fields=['status', 'updated_at'])

            # INVAR-04: OutboxEvent in same transaction
            OutboxEvent.objects.create(
                business_key=f"proposal:{proposal.id}",
                event_type="action_proposal.created",
                payload={
                    "proposal_id": str(proposal.id),
                    "run_id": str(run.id),
                    "action_key": proposal.action_key,
                    "verdict": decision.verdict,
                    "status": proposal.status,
                },
                redaction_class="STRICT_PII",
                status=OutboxStatus.PENDING,
            )

        return api_success(
            data={
                "proposal_id": str(proposal.id),
                "run_id": str(run.id),
                "tool_call_id": proposal.tool_call_id,
                "action_key": proposal.action_key,
                "risk_tier": proposal.risk_tier,
                "status": proposal.status,
                "run_status": run.status,
                "verdict": decision.verdict,
                "reason_code": decision.reason_code,
            },
            meta={"replayed": False},
            status_code=201
        )
