"""
agent_runtime/services/handoff_isolation.py

Phase 06 WP3: Handoff Isolation Service.
Enforces INVAR-P06-05: Handoff External Send Lock.
Blocks automated external messages whenever an active Human Handoff exists (PENDING or ASSIGNED).
Unlocks external sending only when HandoffCase transitions to RESOLVED or DISMISSED.
"""

import logging
from typing import Any, Dict, Optional, Tuple
from django.contrib.contenttypes.models import ContentType

from agent_runtime.models.action_proposal import ActionProposal
from agent_runtime.models.agent_run import AgentRun
from agent_runtime.models.enums import HandoffStatus
from agent_runtime.models.handoff_case import HandoffCase

logger = logging.getLogger(__name__)


class HandoffIsolationService:
    """
    Service enforcing INVAR-P06-05: Handoff External Send Lock.
    Active handoffs in PENDING or ASSIGNED state strictly lock external sending.
    RESOLVED or DISMISSED cases release the lock.
    """

    LOCKED_STATUSES = (HandoffStatus.PENDING, HandoffStatus.ASSIGNED)
    UNLOCKED_STATUSES = (HandoffStatus.RESOLVED, HandoffStatus.DISMISSED)

    @classmethod
    def find_related_cases(
        cls,
        target_type: Optional[str] = None,
        target_id: Optional[Any] = None,
        run_id: Optional[Any] = None,
    ):
        """
        Query HandoffCase queryset associated with a run or domain target.
        """
        if run_id is not None:
            return HandoffCase.objects.filter(run_id=run_id).order_by("-created_at")

        if not target_type or target_id is None:
            return HandoffCase.objects.none()

        norm_type = str(target_type).lower().rstrip("s")
        target_id_str = str(target_id)

        if norm_type == "run":
            return HandoffCase.objects.filter(run_id=target_id).order_by("-created_at")

        if norm_type == "proposal":
            proposal = ActionProposal.objects.filter(pk=target_id).first()
            if proposal and proposal.run_id:
                return HandoffCase.objects.filter(run_id=proposal.run_id).order_by("-created_at")
            return HandoffCase.objects.none()

        # For CRM models (deal, request, task, lead, company, etc.)
        try:
            ct = ContentType.objects.filter(model=norm_type).first()
            if ct:
                runs = AgentRun.objects.filter(
                    target_content_type=ct,
                    target_object_id=target_id_str,
                )
                return HandoffCase.objects.filter(run__in=runs).order_by("-created_at")
        except Exception as exc:
            logger.warning("Error resolving ContentType for %s: %s", norm_type, exc)

        return HandoffCase.objects.none()

    @classmethod
    def is_external_send_locked(
        cls,
        target_type: Optional[str] = None,
        target_id: Optional[Any] = None,
        run_id: Optional[Any] = None,
    ) -> Tuple[bool, Optional[HandoffCase]]:
        """
        Check if external sending is locked.
        Returns:
            (external_send_locked: bool, case: Optional[HandoffCase])
        """
        cases = cls.find_related_cases(
            target_type=target_type, target_id=target_id, run_id=run_id
        )

        # 1. Any case in PENDING or ASSIGNED locks external sending
        active_case = cases.filter(status__in=cls.LOCKED_STATUSES).first()
        if active_case:
            return True, active_case

        # 2. If no active lock, return latest case (e.g. RESOLVED or DISMISSED) or None
        latest_case = cases.first()
        return False, latest_case

    @classmethod
    def get_handoff_status_summary(
        cls,
        target_type: Optional[str] = None,
        target_id: Optional[Any] = None,
        run_id: Optional[Any] = None,
    ) -> Dict[str, Any]:
        """
        Get structured summary of handoff status for the given target or run.
        """
        locked, case = cls.is_external_send_locked(
            target_type=target_type, target_id=target_id, run_id=run_id
        )

        return {
            "external_send_locked": bool(locked),
            "case_number": case.case_number if case else None,
            "status": case.status if case else None,
            "summary": case.summary if case else "",
            "reason_code": case.reason_code if case else None,
            "created_at": (
                case.created_at.isoformat()
                if (case and getattr(case, "created_at", None))
                else None
            ),
            "resolved_at": (
                case.resolved_at.isoformat()
                if (case and getattr(case, "resolved_at", None))
                else None
            ),
        }
