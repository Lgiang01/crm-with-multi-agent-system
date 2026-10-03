"""
Proposal Ingestion Service for Django Control Plane.
Ingests ResponseDTO returned by AI Reasoning Sidecar, saves ActionProposals,
triggers Policy Engine evaluation, and updates AgentRun FSM lifecycle atomically.
INVAR-P04-05: Zero CRM mutation on failure. All writes occur inside transaction.atomic().
"""

import logging
from typing import Any, Dict, List, Optional
from uuid import UUID
from django.db import transaction
from django.utils import timezone

from agent_runtime.dto.sidecar_dtos import AgentRunResponseDTO, ExecutionState
from agent_runtime.models import (
    ActionProposal,
    AgentRun,
    OutboxEvent,
    ProposalStatus,
    RiskTier,
    RunStatus,
)
from agent_runtime.policy import ActorContext, PolicyEvaluator

logger = logging.getLogger(__name__)


class ProposalIngestError(Exception):
    """Base exception for proposal ingestion failures."""
    pass


class AgentRunNotFoundError(ProposalIngestError):
    """Raised when target AgentRun does not exist in DB."""
    pass


class ProposalIngestService:
    """
    Ingests sidecar reasoning results and integrates them with the Control Plane.
    """

    @classmethod
    def ingest_response(
        cls,
        run_id: UUID,
        response_dto: AgentRunResponseDTO,
        actor_override: Optional[Any] = None,
    ) -> Dict[str, Any]:
        """
        Atomically process sidecar ResponseDTO and advance AgentRun state.
        """
        if isinstance(response_dto, dict):
            response_dto = AgentRunResponseDTO.model_validate(response_dto)

        run = AgentRun.objects.filter(id=run_id).select_related('actor', 'department').first()
        if not run:
            raise AgentRunNotFoundError(f"AgentRun with ID '{run_id}' not found.")

        actor = actor_override or run.actor
        actor_ctx = ActorContext.from_user(actor)

        saved_proposals: List[ActionProposal] = []
        verdicts: List[Dict[str, Any]] = []

        with transaction.atomic():
            # 1. Update AgentRun tokens and status
            run.tokens_used = (run.tokens_used or 0) + response_dto.total_tokens_used

            if response_dto.execution_state == ExecutionState.FAILED:
                run.status = RunStatus.NEEDS_ATTENTION
                run.error_message = response_dto.error_message or "Sidecar execution failed."
            elif response_dto.execution_state == ExecutionState.WAITING_HUMAN:
                run.status = RunStatus.WAITING_HUMAN
            elif response_dto.execution_state == ExecutionState.COMPLETED:
                run.status = RunStatus.PROPOSED
            elif response_dto.execution_state == ExecutionState.CANCELLED:
                run.status = RunStatus.CANCELLED

            # 2. Ingest Proposals
            for prop_dto in response_dto.proposals:
                # Map risk string to RiskTier enum
                risk_tier_val = prop_dto.estimated_risk.upper()
                if risk_tier_val not in RiskTier.values:
                    risk_tier_val = RiskTier.HIGH

                proposal = ActionProposal.objects.create(
                    id=prop_dto.proposal_id,
                    run=run,
                    tool_call_id=f"sidecar-call-{prop_dto.proposal_id}",
                    action_key=prop_dto.action_key,
                    risk_tier=risk_tier_val,
                    sanitized_input=prop_dto.sanitized_payload,
                    status=ProposalStatus.PROPOSED,
                )
                saved_proposals.append(proposal)

                # 3. Evaluate Policy Engine for each proposal
                decision = PolicyEvaluator.evaluate(
                    proposal=proposal,
                    run=run,
                    actor=actor_ctx,
                    action_key=prop_dto.action_key,
                    persist_decision=True,
                )

                verdicts.append({
                    "proposal_id": str(proposal.id),
                    "action_key": proposal.action_key,
                    "verdict": decision.verdict,
                    "reason_code": decision.reason_code,
                })

            # Save run changes
            run.save(update_fields=['tokens_used', 'status', 'error_message', 'updated_at'])

            # 4. Record transactional outbox event
            OutboxEvent.objects.create(
                business_key=f"run-{run.id}",
                event_type="agent_run.proposals_ingested",
                payload={
                    "run_id": str(run.id),
                    "execution_state": response_dto.execution_state.value,
                    "proposals_count": len(saved_proposals),
                    "total_tokens_used": response_dto.total_tokens_used,
                },
            )

        return {
            "run_id": str(run.id),
            "status": run.status,
            "proposals_ingested": len(saved_proposals),
            "verdicts": verdicts,
        }
