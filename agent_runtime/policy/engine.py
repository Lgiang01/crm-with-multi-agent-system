"""
Agent 0 Deterministic Policy Evaluator.
Executes a 9-step deterministic evaluation process for all AI action proposals:
1. STATIC_DENY_MUTATIONS check
2. Action Registry check
3. Reload fresh target from DB
4. Stale Revision check (REQ-04)
5. Department Boundary check (PERM-02)
6. Actor Permission check (PERM-01, PERM-03)
7. Evidence Citation check
8. Risk Tier Evaluation (LOW -> ALLOW_BOUNDED, MEDIUM/HIGH -> REQUIRE_APPROVAL)
9. Fail-Closed on ambiguity (INVAR-05 -> NEEDS_ATTENTION)

Appends immutable PolicyDecision audit records on every evaluation.
"""
import hashlib
import json
import logging
from typing import Any, Dict, List, Optional, Union
from django.apps import apps
from django.core.exceptions import PermissionDenied

from agent_runtime.models.enums import PolicyVerdict, RiskTier
from agent_runtime.models.policy_decision import PolicyDecision
from agent_runtime.models.action_proposal import ActionProposal
from agent_runtime.models.agent_run import AgentRun
from common.utils.helpers import get_department_id
from crm.services.dto import get_revision

from .actor_context import ActorContext, check_actor_permission
from .deny_list import STATIC_DENY_MUTATIONS, is_static_denied
from .exceptions import (
    EvidenceMissingError,
    PermissionDeniedError,
    PolicyBlockedError,
    StaleRevisionError,
    TargetNotFoundError,
)
from .registry import ActionDefinition, static_action_registry

logger = logging.getLogger(__name__)


class PolicyEvaluator:
    """
    Agent 0 Deterministic Safety Engine.
    Operates on server-derived authority; untrusted client/sidecar assertions are never used.
    """
    POLICY_VERSION: str = '1.0.0'
    EVALUATOR_VERSION: str = 'Agent0PolicyEngine-1.0'

    @classmethod
    def evaluate(
        cls,
        proposal: Optional[ActionProposal] = None,
        run: Optional[AgentRun] = None,
        actor: Optional[Union[ActorContext, Any]] = None,
        action_key: Optional[str] = None,
        target: Optional[Any] = None,
        payload: Optional[Dict[str, Any]] = None,
        expected_revision: Optional[str] = None,
        evidence_ids: Optional[List[str]] = None,
        persist_decision: bool = True,
        raise_on_blocked: bool = False,
    ) -> PolicyDecision:
        """
        Execute 9-step deterministic policy evaluation and record append-only PolicyDecision.
        """
        # Resolve Run and Proposal references
        if proposal is not None:
            run = run or proposal.run
            action_key = action_key or proposal.action_key
            target = target or proposal.target
            payload = payload or proposal.sanitized_input or {}
            expected_revision = expected_revision or proposal.target_revision or payload.get('expected_revision')
            evidence_ids = evidence_ids or proposal.evidence_revision_ids or payload.get('evidence_refs') or []
        else:
            payload = payload or {}
            evidence_ids = evidence_ids or payload.get('evidence_refs') or []

        # Resolve ActorContext server-side (INVAR-01)
        actor_context = cls._resolve_actor_context(actor=actor, run=run)

        # Wrap in 9-step pipeline with fail-closed safety (Step 9)
        try:
            return cls._execute_pipeline(
                run=run,
                proposal=proposal,
                actor=actor_context,
                action_key=action_key or '',
                target=target,
                payload=payload,
                expected_revision=expected_revision,
                evidence_ids=evidence_ids,
                persist_decision=persist_decision,
                raise_on_blocked=raise_on_blocked,
            )
        except (PolicyBlockedError, StaleRevisionError, PermissionDeniedError,
                TargetNotFoundError, EvidenceMissingError) as known_err:
            if raise_on_blocked:
                raise
            # If exception was raised internally and not yet recorded
            return cls._record_decision(
                run=run,
                proposal=proposal,
                verdict=PolicyVerdict.BLOCKED,
                reason_code=getattr(known_err, 'reason_code', 'POLICY_BLOCKED'),
                actor=actor_context,
                action_key=action_key or '',
                violation_details=getattr(known_err, 'details', {'error': str(known_err)}),
                evidence_ids=evidence_ids,
                persist=persist_decision,
            )
        except Exception as exc:
            # Step 9: Fail-closed on ambiguity / unexpected exception (INVAR-05)
            logger.exception("Unexpected exception in PolicyEvaluator pipeline: %s", exc)
            decision = cls._record_decision(
                run=run,
                proposal=proposal,
                verdict=PolicyVerdict.NEEDS_ATTENTION,
                reason_code='SYSTEM_AMBIGUITY',
                actor=actor_context,
                action_key=action_key or '',
                violation_details={
                    'error_type': exc.__class__.__name__,
                    'error_message': str(exc),
                    'invariant': 'INVAR-05: Fail-closed to NEEDS_ATTENTION on ambiguity',
                },
                evidence_ids=evidence_ids,
                persist=persist_decision,
            )
            return decision

    @classmethod
    def _execute_pipeline(
        cls,
        run: Optional[AgentRun],
        proposal: Optional[ActionProposal],
        actor: ActorContext,
        action_key: str,
        target: Optional[Any],
        payload: Dict[str, Any],
        expected_revision: Optional[str],
        evidence_ids: List[str],
        persist_decision: bool,
        raise_on_blocked: bool,
    ) -> PolicyDecision:
        """Internal 9-step execution logic."""

        # ---------------------------------------------------------
        # Step 1: Check STATIC_DENY_MUTATIONS (Strictly Forbidden)
        # ---------------------------------------------------------
        if is_static_denied(action_key):
            details = {
                'action_key': action_key,
                'rule': 'STATIC_DENY_MUTATIONS',
                'message': f"Action '{action_key}' is strictly forbidden by policy.",
            }
            decision = cls._record_decision(
                run=run,
                proposal=proposal,
                verdict=PolicyVerdict.BLOCKED,
                reason_code='STATIC_DENY_LIST_MATCH',
                actor=actor,
                action_key=action_key,
                violation_details=details,
                evidence_ids=evidence_ids,
                persist=persist_decision,
            )
            if raise_on_blocked:
                raise PolicyBlockedError(details['message'], reason_code='STATIC_DENY_LIST_MATCH', details=details)
            return decision

        # ---------------------------------------------------------
        # Step 2: Check Static Action Registry
        # ---------------------------------------------------------
        action_def = static_action_registry.get(action_key)
        if not action_def:
            details = {
                'action_key': action_key,
                'message': f"Action '{action_key}' is not registered in static action registry.",
            }
            decision = cls._record_decision(
                run=run,
                proposal=proposal,
                verdict=PolicyVerdict.BLOCKED,
                reason_code='UNREGISTERED_ACTION',
                actor=actor,
                action_key=action_key,
                violation_details=details,
                evidence_ids=evidence_ids,
                persist=persist_decision,
            )
            if raise_on_blocked:
                raise PolicyBlockedError(details['message'], reason_code='UNREGISTERED_ACTION', details=details)
            return decision

        # ---------------------------------------------------------
        # Step 3: Reload Fresh Target from DB
        # ---------------------------------------------------------
        target_obj = cls._resolve_fresh_target(action_def=action_def, target=target, payload=payload, proposal=proposal)
        if action_def.target_model_name and target_obj is None:
            # Check if this action requires an existing target entity
            target_id = cls._extract_target_id(target=target, payload=payload, proposal=proposal)
            if target_id is not None:
                details = {
                    'target_model': action_def.target_model_name,
                    'target_id': str(target_id),
                    'message': f"Target {action_def.target_model_name} with ID {target_id} not found in database.",
                }
                decision = cls._record_decision(
                    run=run,
                    proposal=proposal,
                    verdict=PolicyVerdict.BLOCKED,
                    reason_code='TARGET_NOT_FOUND',
                    actor=actor,
                    action_key=action_key,
                    violation_details=details,
                    evidence_ids=evidence_ids,
                    persist=persist_decision,
                )
                if raise_on_blocked:
                    raise TargetNotFoundError(details['message'], details=details)
                return decision
            elif action_key in (
                'request.convert',
                'deal.update_stage',
                'deal.close',
                'crm.convert_request',
                'crm.update_deal_stage',
                'crm.close_deal',
                'CRM_UPDATE_DEAL_STAGE',
                'CRM_CLOSE_DEAL',
            ):
                details = {
                    'action_key': action_key,
                    'message': f"Action '{action_key}' requires an existing target entity.",
                }
                decision = cls._record_decision(
                    run=run,
                    proposal=proposal,
                    verdict=PolicyVerdict.BLOCKED,
                    reason_code='TARGET_REQUIRED',
                    actor=actor,
                    action_key=action_key,
                    violation_details=details,
                    evidence_ids=evidence_ids,
                    persist=persist_decision,
                )
                if raise_on_blocked:
                    raise PolicyBlockedError(details['message'], reason_code='TARGET_REQUIRED', details=details)
                return decision

        # ---------------------------------------------------------
        # Step 4: Stale Revision Check (REQ-04)
        # ---------------------------------------------------------
        if target_obj is not None:
            current_rev = get_revision(target_obj)
            exp_rev = expected_revision or (payload.get('expected_revision') if isinstance(payload, dict) else None)
            if exp_rev is not None and str(exp_rev) != str(current_rev):
                details = {
                    'rule': 'REQ-04',
                    'expected_revision': str(exp_rev),
                    'current_revision': str(current_rev),
                    'target_id': str(target_obj.pk),
                    'message': f"REQ-04: Stale revision detected. Expected {exp_rev}, but database revision is {current_rev}.",
                }
                decision = cls._record_decision(
                    run=run,
                    proposal=proposal,
                    verdict=PolicyVerdict.BLOCKED,
                    reason_code='STALE_REVISION',
                    actor=actor,
                    action_key=action_key,
                    violation_details=details,
                    evidence_ids=evidence_ids,
                    persist=persist_decision,
                )
                if raise_on_blocked:
                    raise StaleRevisionError(details['message'], details=details)
                return decision

        # ---------------------------------------------------------
        # Step 5: Department Boundary Check (PERM-02)
        # ---------------------------------------------------------
        if actor.is_operator:
            # Check target entity department
            if target_obj is not None:
                obj_dept_id = getattr(target_obj, 'department_id', None)
                if obj_dept_id is None and hasattr(target_obj, 'owner') and target_obj.owner:
                    obj_dept_id = get_department_id(target_obj.owner)

                if obj_dept_id is not None and obj_dept_id != actor.department_id:
                    details = {
                        'rule': 'PERM-02',
                        'actor_department': actor.department_id,
                        'target_department': obj_dept_id,
                        'message': f"PERM-02: Operator in department {actor.department_id} cannot mutate object in department {obj_dept_id}.",
                    }
                    decision = cls._record_decision(
                        run=run,
                        proposal=proposal,
                        verdict=PolicyVerdict.BLOCKED,
                        reason_code='CROSS_DEPARTMENT_DENIED',
                        actor=actor,
                        action_key=action_key,
                        violation_details=details,
                        evidence_ids=evidence_ids,
                        persist=persist_decision,
                    )
                    if raise_on_blocked:
                        raise PermissionDeniedError(details['message'], reason_code='CROSS_DEPARTMENT_DENIED', details=details)
                    return decision

            # Check payload requested department
            payload_dept_id = payload.get('department_id') if isinstance(payload, dict) else None
            if payload_dept_id is not None and payload_dept_id != actor.department_id:
                details = {
                    'rule': 'PERM-02',
                    'actor_department': actor.department_id,
                    'payload_department': payload_dept_id,
                    'message': f"PERM-02: Operator cannot create or assign records into external department {payload_dept_id}.",
                }
                decision = cls._record_decision(
                    run=run,
                    proposal=proposal,
                    verdict=PolicyVerdict.BLOCKED,
                    reason_code='CROSS_DEPARTMENT_DENIED',
                    actor=actor,
                    action_key=action_key,
                    violation_details=details,
                    evidence_ids=evidence_ids,
                    persist=persist_decision,
                )
                if raise_on_blocked:
                    raise PermissionDeniedError(details['message'], reason_code='CROSS_DEPARTMENT_DENIED', details=details)
                return decision

        # ---------------------------------------------------------
        # Step 6: Actor Permission Check (PERM-01, PERM-03)
        # ---------------------------------------------------------
        # Object-level check
        if target_obj is not None and not check_actor_permission(actor, target_obj):
            details = {
                'rule': 'PERM-03',
                'actor_id': actor.user_id,
                'target_id': str(target_obj.pk),
                'message': f"PERM-03: Actor {actor.user_id} does not have domain permission to mutate target {target_obj}.",
            }
            decision = cls._record_decision(
                run=run,
                proposal=proposal,
                verdict=PolicyVerdict.BLOCKED,
                reason_code='PERMISSION_DENIED',
                actor=actor,
                action_key=action_key,
                violation_details=details,
                evidence_ids=evidence_ids,
                persist=persist_decision,
            )
            if raise_on_blocked:
                raise PermissionDeniedError(details['message'], details=details)
            return decision

        # Model-level permission checks
        if actor.user and action_def.required_permissions:
            missing_perms = [
                perm for perm in action_def.required_permissions
                if not (actor.is_superuser or actor.user.has_perm(perm))
            ]
            if missing_perms:
                details = {
                    'rule': 'PERM-01',
                    'actor_id': actor.user_id,
                    'missing_permissions': missing_perms,
                    'message': f"PERM-01: Actor lacks required model permissions: {missing_perms}.",
                }
                decision = cls._record_decision(
                    run=run,
                    proposal=proposal,
                    verdict=PolicyVerdict.BLOCKED,
                    reason_code='PERMISSION_DENIED',
                    actor=actor,
                    action_key=action_key,
                    violation_details=details,
                    evidence_ids=evidence_ids,
                    persist=persist_decision,
                )
                if raise_on_blocked:
                    raise PermissionDeniedError(details['message'], details=details)
                return decision

        # ---------------------------------------------------------
        # Step 7: Check Evidence (Provenance & Grounding)
        # ---------------------------------------------------------
        if action_def.requires_evidence:
            if not evidence_ids or len(evidence_ids) == 0:
                details = {
                    'action_key': action_key,
                    'rule': 'EVIDENCE_REQUIRED',
                    'message': f"Action '{action_key}' requires verified evidence provenance citations.",
                }
                decision = cls._record_decision(
                    run=run,
                    proposal=proposal,
                    verdict=PolicyVerdict.BLOCKED,
                    reason_code='EVIDENCE_MISSING',
                    actor=actor,
                    action_key=action_key,
                    violation_details=details,
                    evidence_ids=evidence_ids,
                    persist=persist_decision,
                )
                if raise_on_blocked:
                    raise EvidenceMissingError(details['message'], details=details)
                return decision

        # ---------------------------------------------------------
        # Step 8: Evaluate Risk Tier (LOW -> ALLOW_BOUNDED, MEDIUM/HIGH -> REQUIRE_APPROVAL)
        # INVAR-P10-06: Strictly block BOUNDED_AUTO for terminal stage / close deal / dual approval proposals.
        # Requires 100% Human-in-the-Loop approval (requires_human_approval=True).
        # ---------------------------------------------------------
        is_deal_close = action_key in (
            'CRM_CLOSE_DEAL',
            'crm.close_deal',
            'deal.close',
        )
        is_deal_stage = action_key in (
            'CRM_UPDATE_DEAL_STAGE',
            'crm.update_deal_stage',
            'deal.update_stage',
        )
        requires_dual = (
            payload.get('requires_dual_approval') is True
            or (proposal is not None and getattr(proposal, 'requires_dual_approval', False))
        )
        if is_deal_stage and not requires_dual:
            target_stage_id = payload.get('target_stage_id')
            if target_stage_id:
                try:
                    from agent_runtime.services.deal_stage_classification import (
                        classify_deal_stage,
                        requires_dual_approval as check_requires_dual,
                    )
                    st_cls = classify_deal_stage(target_stage_id)
                    requires_dual = check_requires_dual(st_cls)
                except Exception:
                    pass

        if is_deal_close or (is_deal_stage and requires_dual):
            # INVAR-P10-06: 100% Human-in-the-loop required; BOUNDED_AUTO strictly prohibited
            verdict = PolicyVerdict.REQUIRE_APPROVAL
            reason_code = 'TERMINAL_DEAL_REQUIRES_HUMAN_APPROVAL'
            details = {
                'risk_tier': RiskTier.CRITICAL,
                'execution_mode': 'HITL_APPROVAL',
                'requires_human_approval': True,
                'requires_dual_approval': True,
            }
        elif action_def.risk_tier == RiskTier.LOW:
            verdict = PolicyVerdict.ALLOW_BOUNDED
            reason_code = 'LOW_RISK_BOUNDED_AUTO'
            details = {'risk_tier': RiskTier.LOW, 'execution_mode': 'BOUNDED_AUTO'}
        else:
            verdict = PolicyVerdict.REQUIRE_APPROVAL
            reason_code = 'RISK_TIER_REQUIRES_APPROVAL'
            details = {'risk_tier': action_def.risk_tier, 'execution_mode': 'HITL_APPROVAL'}


        return cls._record_decision(
            run=run,
            proposal=proposal,
            verdict=verdict,
            reason_code=reason_code,
            actor=actor,
            action_key=action_key,
            violation_details=details,
            evidence_ids=evidence_ids,
            persist=persist_decision,
        )

    @classmethod
    def _record_decision(
        cls,
        run: Optional[AgentRun],
        proposal: Optional[ActionProposal],
        verdict: str,
        reason_code: str,
        actor: Optional[ActorContext] = None,
        action_key: str = '',
        violation_details: Optional[Dict[str, Any]] = None,
        evidence_ids: Optional[List[str]] = None,
        persist: bool = True,
    ) -> PolicyDecision:
        """Create and persist append-only PolicyDecision."""
        violation_details = violation_details or {}
        evidence_ids = evidence_ids or []

        # Calculate hashes
        actor_id_str = str(actor.user_id) if actor else '0'
        dept_id_str = str(actor.department_id) if actor and actor.department_id is not None else '0'
        scope_raw = f"{actor_id_str}:{dept_id_str}:{action_key}"
        scope_hash = hashlib.sha256(scope_raw.encode('utf-8')).hexdigest()

        evidence_raw = json.dumps(sorted(evidence_ids), sort_keys=True) if evidence_ids else ''
        evidence_hash = hashlib.sha256(evidence_raw.encode('utf-8')).hexdigest() if evidence_raw else ''

        decision = PolicyDecision(
            run=run,
            proposal=proposal,
            verdict=verdict,
            reason_code=reason_code,
            policy_version=cls.POLICY_VERSION,
            evaluator_version=cls.EVALUATOR_VERSION,
            scope_hash=scope_hash,
            evidence_hash=evidence_hash,
            violation_details=violation_details,
        )

        if persist and run is not None:
            # PolicyDecision enforces append-only: save() will raise if updating existing
            decision.save()

        return decision

    @classmethod
    def _resolve_actor_context(cls, actor: Optional[Union[ActorContext, Any]], run: Optional[AgentRun]) -> ActorContext:
        """Resolve ActorContext strictly from server state."""
        if isinstance(actor, ActorContext):
            return actor
        if actor is not None and getattr(actor, 'is_authenticated', False):
            return ActorContext.from_user(actor)
        if run is not None and run.actor:
            return ActorContext.from_user(run.actor)
        raise PermissionDeniedError("Actor context could not be resolved from server.", reason_code='UNRESOLVED_ACTOR')

    @classmethod
    def _extract_target_id(cls, target: Optional[Any], payload: Dict[str, Any], proposal: Optional[ActionProposal]) -> Optional[Any]:
        """Extract primary key for target entity from available contexts."""
        if target is not None:
            return getattr(target, 'pk', getattr(target, 'id', None))
        if proposal is not None and proposal.target_object_id:
            return proposal.target_object_id
        for key in ('request_id', 'deal_id', 'task_id', 'target_id', 'id', 'pk'):
            if key in payload and payload[key]:
                return payload[key]
        return None

    @classmethod
    def _resolve_fresh_target(
        cls,
        action_def: ActionDefinition,
        target: Optional[Any],
        payload: Dict[str, Any],
        proposal: Optional[ActionProposal],
    ) -> Optional[Any]:
        """Reload fresh model instance from DB by ID."""
        if not action_def.target_model_name:
            return target

        target_id = cls._extract_target_id(target=target, payload=payload, proposal=proposal)
        if target_id is None:
            return None

        try:
            app_label, model_name = action_def.target_model_name.split('.')
            model_class = apps.get_model(app_label, model_name)
            return model_class.objects.filter(pk=target_id).first()
        except Exception as exc:
            logger.warning("Could not reload target model %s with ID %s: %s", action_def.target_model_name, target_id, exc)
            return None
