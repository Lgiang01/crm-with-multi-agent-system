"""
Governance Projection Service.
Projects ActionProposal ORM instances into ACL-filtered, PII-redacted,
and template-safe ProjectedProposal objects for UI and API consumption.
Enforces invariant: Templates MUST NOT receive raw QuerySets.
"""

from dataclasses import asdict, dataclass, field
from datetime import datetime
from typing import Any, Dict, Iterable, List, Optional

from common.utils.helpers import get_department_id
from agent_runtime.models import (
    ActionProposal,
    PolicyVerdict,
    ProposalStatus,
    RiskTier,
    RunStatus,
)
from agent_runtime.policy.actor_context import ActorContext
from agent_runtime.services.diff import DiffField, DiffService
from agent_runtime.services.redaction import RedactionService


@dataclass
class ProjectedProposal:
    """
    Projected, redacted, and permission-annotated view of an ActionProposal.
    Implements dictionary-like access and to_dict() for seamless use in
    both Django templates and JSON responses.
    """
    id: str
    run_id: str
    action_key: str
    risk_tier: str
    status: str
    sanitized_input: Dict[str, Any]
    evidence_revision_ids: List[Any]
    target_content_type: Optional[str]
    target_object_id: Optional[str]
    target_revision: str
    policy_verdict: Optional[str]
    policy_reason_code: str
    policy_violation_details: Dict[str, Any]
    diff: Dict[str, Any]
    diff_fields: List[DiffField]
    claimed_by_id: Optional[int]
    claimed_by_username: Optional[str]
    claimed_at: Optional[datetime]
    approved_by_id: Optional[int]
    approved_by_username: Optional[str]
    rejected_by_id: Optional[int]
    rejected_by_username: Optional[str]
    rejection_reason: str
    reconciliation_note: str
    revision: int
    created_at: datetime
    resolved_at: Optional[datetime]
    expires_at: Optional[datetime]
    can_claim: bool
    can_approve: bool
    can_reject: bool
    can_reconcile: bool

    def to_dict(self) -> Dict[str, Any]:
        result = asdict(self)
        result["diff_fields"] = [df.to_dict() for df in self.diff_fields]
        return result

    def __getitem__(self, item: str) -> Any:
        try:
            return getattr(self, item)
        except AttributeError:
            raise KeyError(item)

    def get(self, item: str, default: Any = None) -> Any:
        return getattr(self, item, default)

    def keys(self):
        return [f.name for f in self.__dataclass_fields__.values()]

    def values(self):
        return [getattr(self, f.name) for f in self.__dataclass_fields__.values()]

    def items(self):
        return [(f.name, getattr(self, f.name)) for f in self.__dataclass_fields__.values()]

    def __contains__(self, item: str) -> bool:
        return hasattr(self, item)


class GovernanceProjectionService:
    """
    Transforms ActionProposal database records into projected DTOs,
    applying PII redaction and role-based action permissions.
    """

    @classmethod
    def project_proposal(
        cls,
        proposal: ActionProposal,
        actor: ActorContext,
    ) -> ProjectedProposal:
        """
        Project a single ActionProposal instance according to the actor's context.
        """
        # Resolve target department id for ACL
        target_dept_id = None
        if proposal.run and proposal.run.department_id:
            target_dept_id = proposal.run.department_id
        elif proposal.target:
            target_dept_id = getattr(proposal.target, 'department_id', None)
            if target_dept_id is None and hasattr(proposal.target, 'owner') and proposal.target.owner:
                target_dept_id = get_department_id(proposal.target.owner)

        # 1. Fetch latest PolicyDecision for proposal
        latest_decision = proposal.policy_decisions.order_by('-decided_at').first()
        policy_verdict = latest_decision.verdict if latest_decision else None
        policy_reason_code = latest_decision.reason_code if latest_decision else ""
        policy_violation_details = latest_decision.violation_details if latest_decision else {}

        # 2. Redact sanitized_input according to ActorContext
        redacted_input = RedactionService.redact_dict(
            data=proposal.sanitized_input,
            actor=actor,
            target_department_id=target_dept_id,
        )

        # 3. Compute Diff
        proposal_diff = DiffService.compute_proposal_diff(proposal=proposal, actor=actor)

        # 4. Compute action permissions
        can_claim = cls._can_claim(proposal, actor, target_dept_id)
        can_approve = cls._can_approve(proposal, actor, target_dept_id)
        can_reject = cls._can_reject(proposal, actor, target_dept_id)
        can_reconcile = cls._can_reconcile(proposal, actor, policy_verdict)

        # 5. Format target content type
        target_ct_str = None
        if proposal.target_content_type:
            target_ct_str = f"{proposal.target_content_type.app_label}.{proposal.target_content_type.model}"

        return ProjectedProposal(
            id=str(proposal.id),
            run_id=str(proposal.run_id),
            action_key=proposal.action_key,
            risk_tier=proposal.risk_tier,
            status=proposal.status,
            sanitized_input=redacted_input,
            evidence_revision_ids=proposal.evidence_revision_ids,
            target_content_type=target_ct_str,
            target_object_id=proposal.target_object_id,
            target_revision=proposal.target_revision,
            policy_verdict=policy_verdict,
            policy_reason_code=policy_reason_code,
            policy_violation_details=policy_violation_details,
            diff=proposal_diff.to_dict(),
            diff_fields=proposal_diff.fields,
            claimed_by_id=proposal.claimed_by_id,
            claimed_by_username=proposal.claimed_by.username if proposal.claimed_by else None,
            claimed_at=proposal.claimed_at,
            approved_by_id=proposal.approved_by_id,
            approved_by_username=proposal.approved_by.username if proposal.approved_by else None,
            rejected_by_id=proposal.rejected_by_id,
            rejected_by_username=proposal.rejected_by.username if proposal.rejected_by else None,
            rejection_reason=proposal.rejection_reason,
            reconciliation_note=proposal.reconciliation_note,
            revision=proposal.revision,
            created_at=proposal.created_at,
            resolved_at=proposal.resolved_at,
            expires_at=proposal.expires_at,
            can_claim=can_claim,
            can_approve=can_approve,
            can_reject=can_reject,
            can_reconcile=can_reconcile,
        )

    @classmethod
    def project_queryset(
        cls,
        proposals: Iterable[ActionProposal],
        actor: ActorContext,
    ) -> List[ProjectedProposal]:
        """
        Projects an iterable or QuerySet of ActionProposals into a list of ProjectedProposals.
        Guarantees that raw QuerySets are never exposed to templates.
        """
        return [cls.project_proposal(prop, actor) for prop in proposals]

    @classmethod
    def _can_claim(
        cls,
        proposal: ActionProposal,
        actor: ActorContext,
        target_dept_id: Optional[int],
    ) -> bool:
        """Determines if the actor can claim this proposal."""
        if proposal.status != ProposalStatus.PROPOSED:
            return False
        if proposal.claimed_by_id is not None:
            return False

        if actor.is_superuser or actor.is_superoperator or actor.is_chief:
            return True

        if proposal.target and actor.check_permission(proposal.target):
            return True

        if actor.is_operator:
            return bool(
                target_dept_id is not None
                and actor.department_id is not None
                and target_dept_id == actor.department_id
            )

        if actor.is_manager:
            return bool(
                target_dept_id is not None
                and actor.department_id is not None
                and target_dept_id == actor.department_id
            )

        return False

    @classmethod
    def _can_approve(
        cls,
        proposal: ActionProposal,
        actor: ActorContext,
        target_dept_id: Optional[int],
    ) -> bool:
        """Determines if the actor is authorized to approve this proposal."""
        if proposal.status != ProposalStatus.PROPOSED:
            return False

        # If claimed by another user and actor is not superuser, cannot approve
        if (
            proposal.claimed_by_id is not None
            and proposal.claimed_by_id != actor.user_id
            and not actor.is_superuser
        ):
            return False

        # High or Critical risk requires Chief or Superoperator or Superuser
        if proposal.risk_tier in (RiskTier.HIGH, RiskTier.CRITICAL):
            return bool(actor.is_superuser or actor.is_chief or actor.is_superoperator)

        # Low or Medium risk allows Managers or Department Operators
        if actor.is_superuser or actor.is_chief or actor.is_superoperator or actor.is_manager:
            return True

        if actor.is_operator:
            return bool(
                target_dept_id is not None
                and actor.department_id is not None
                and target_dept_id == actor.department_id
            )

        return False

    @classmethod
    def _can_reject(
        cls,
        proposal: ActionProposal,
        actor: ActorContext,
        target_dept_id: Optional[int],
    ) -> bool:
        """Determines if the actor is authorized to reject this proposal."""
        return cls._can_approve(proposal, actor, target_dept_id)

    @classmethod
    def _can_reconcile(
        cls,
        proposal: ActionProposal,
        actor: ActorContext,
        policy_verdict: Optional[str],
    ) -> bool:
        """Determines if the actor is authorized to reconcile a proposal in NEEDS_ATTENTION."""
        is_needs_attention = (
            (proposal.run and proposal.run.status == RunStatus.NEEDS_ATTENTION)
            or (policy_verdict == PolicyVerdict.NEEDS_ATTENTION)
        )
        if not is_needs_attention:
            return False

        return bool(actor.is_superuser or actor.is_manager)
