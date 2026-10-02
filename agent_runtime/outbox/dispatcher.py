import datetime
import logging
import traceback
import uuid
from dataclasses import dataclass
from typing import Callable, Dict, List, Optional
from django.db import transaction
from django.utils import timezone

from agent_runtime.kill_switch import is_control_plane_enabled
from agent_runtime.models.enums import OutboxStatus
from agent_runtime.models.outbox_event import OutboxEvent
from .backoff import compute_backoff_delay
from .leasing import SafeLeasing
from .recovery import ZombieLeaseRecovery

logger = logging.getLogger(__name__)

# Registry for downstream event handlers
_EVENT_HANDLERS: Dict[str, Callable[[OutboxEvent], None]] = {}


def register_handler(event_type: str, handler: Callable[[OutboxEvent], None]) -> None:
    """Register a handler for a specific event_type."""
    _EVENT_HANDLERS[event_type] = handler


def unregister_handler(event_type: str) -> None:
    """Unregister a handler for an event_type."""
    _EVENT_HANDLERS.pop(event_type, None)


def clear_handlers() -> None:
    """Clear all registered handlers."""
    _EVENT_HANDLERS.clear()


@dataclass
class BatchResult:
    """Result of processing a single batch of pending outbox events."""
    total_fetched: int = 0
    processed_count: int = 0
    failed_count: int = 0
    dead_letter_count: int = 0


@dataclass
class DispatchCycleResult:
    """Combined result of a full dispatch iteration (recovery + dispatch)."""
    recovered_count: int = 0
    dead_letter_recovery_count: int = 0
    processed_count: int = 0
    failed_count: int = 0
    dead_letter_count: int = 0

    @property
    def total_activity(self) -> int:
        return (
            self.recovered_count
            + self.dead_letter_recovery_count
            + self.processed_count
            + self.failed_count
            + self.dead_letter_count
        )


class DispatcherWorker:
    """
    DispatcherWorker claims pending outbox events in batches using
    select_for_update(skip_locked=True) with safe leasing, dispatches them
    to registered or custom downstream handlers, marks successful events PROCESSED,
    and applies exponential backoff with jitter on error, escalating to
    DEAD_LETTER after max_retries.
    """

    def __init__(
        self,
        worker_id: Optional[str] = None,
        batch_size: int = 50,
        lease_duration: int = 60,
        max_retries: int = 5,
        base_delay: float = 2.0,
        max_delay: float = 300.0,
        handler: Optional[Callable[[OutboxEvent], None]] = None,
        leasing: Optional[SafeLeasing] = None,
        recovery: Optional[ZombieLeaseRecovery] = None,
    ):
        self.worker_id = worker_id or f"worker_{uuid.uuid4().hex[:12]}"
        self.batch_size = max(1, int(batch_size))
        self.lease_duration = max(1, int(lease_duration))
        self.max_retries = max(1, int(max_retries))
        self.base_delay = base_delay
        self.max_delay = max_delay
        self.handler = handler
        self.leasing = leasing or SafeLeasing(default_duration_seconds=self.lease_duration)
        self.recovery = recovery or ZombieLeaseRecovery(
            max_retries=self.max_retries,
            base_delay=self.base_delay,
            max_delay=self.max_delay,
            batch_size=self.batch_size
        )

    def fetch_and_lease_batch(self, batch_size: Optional[int] = None) -> List[OutboxEvent]:
        """
        Atomically fetch pending events eligible for dispatch using
        select_for_update(skip_locked=True) and apply a safe lease.
        """
        limit = batch_size or self.batch_size
        now = timezone.now()

        with transaction.atomic():
            events = list(
                OutboxEvent.objects.filter(
                    status=OutboxStatus.PENDING,
                    available_at__lte=now
                ).order_by('available_at', 'created_at')
                .select_for_update(skip_locked=True)[:limit]
            )

            if not events:
                return []

            lease = self.leasing.create_lease(
                duration_seconds=self.lease_duration,
                worker_id=self.worker_id
            )

            for event in events:
                event.status = OutboxStatus.LEASED
                event.lease_token = lease.token
                event.lease_expires_at = lease.expires_at
                event.save(update_fields=['status', 'lease_token', 'lease_expires_at'])

            return events

    def dispatch_single_event(self, event: OutboxEvent) -> bool:
        """
        Dispatch a single leased event to downstream handler.
        Marks PROCESSED on success, or handles failure with exponential backoff / DEAD_LETTER.
        """
        try:
            # Route to custom worker handler, registered event_type handler, or default
            if self.handler is not None:
                self.handler(event)
            elif event.event_type in _EVENT_HANDLERS:
                _EVENT_HANDLERS[event.event_type](event)
            else:
                self._default_dispatch(event)

            # Success transition to PROCESSED
            now = timezone.now()
            event.status = OutboxStatus.PROCESSED
            event.processed_at = now
            event.lease_token = None
            event.lease_expires_at = None
            event.save(update_fields=[
                'status',
                'processed_at',
                'lease_token',
                'lease_expires_at'
            ])
            logger.info("OutboxEvent %s successfully processed.", event.event_id)
            return True

        except Exception as exc:
            now = timezone.now()
            error_details = f"[{now.isoformat()}] Dispatch exception: {exc}\n{traceback.format_exc()}"
            event.retry_count += 1
            event.lease_token = None
            event.lease_expires_at = None

            if event.retry_count >= self.max_retries:
                event.status = OutboxStatus.DEAD_LETTER
                summary = (
                    f"[{now.isoformat()}] Reached max retries ({self.max_retries}). "
                    f"Moved to DEAD_LETTER."
                )
                event.error_log = f"{event.error_log}\n{summary}\n{error_details}".strip()
                event.save(update_fields=[
                    'status',
                    'retry_count',
                    'lease_token',
                    'lease_expires_at',
                    'error_log'
                ])
                logger.error(
                    "OutboxEvent %s exceeded max retries (%d) -> DEAD_LETTER. Error: %s",
                    event.event_id,
                    self.max_retries,
                    exc
                )
            else:
                delay = compute_backoff_delay(
                    retry_count=event.retry_count,
                    base_delay=self.base_delay,
                    max_delay=self.max_delay,
                    jitter=True
                )
                event.status = OutboxStatus.PENDING
                event.available_at = now + datetime.timedelta(seconds=delay)
                summary = (
                    f"[{now.isoformat()}] Retry #{event.retry_count} scheduled at "
                    f"{event.available_at.isoformat()} (delay: {delay:.2f}s)."
                )
                event.error_log = f"{event.error_log}\n{summary}\n{error_details}".strip()
                event.save(update_fields=[
                    'status',
                    'retry_count',
                    'available_at',
                    'lease_token',
                    'lease_expires_at',
                    'error_log'
                ])
                logger.warning(
                    "OutboxEvent %s dispatch failed (attempt #%d/%d). Retry in %.2fs. Error: %s",
                    event.event_id,
                    event.retry_count,
                    self.max_retries,
                    delay,
                    exc
                )
            return False

    def _default_dispatch(self, event: OutboxEvent) -> None:
        """Default downstream dispatcher: logs receipt of event."""
        logger.info(
            "Default dispatch for event_id=%s type=%s key=%s",
            event.event_id,
            event.event_type,
            event.business_key
        )

    def process_batch(self, batch_size: Optional[int] = None) -> BatchResult:
        """
        Fetch and dispatch a single batch of events.
        """
        events = self.fetch_and_lease_batch(batch_size=batch_size)
        if not events:
            return BatchResult()

        processed = 0
        failed = 0
        dead_letter = 0

        for event in events:
            success = self.dispatch_single_event(event)
            if success:
                processed += 1
            else:
                # Reload or inspect event status to classify failure vs dead_letter
                if event.status == OutboxStatus.DEAD_LETTER:
                    dead_letter += 1
                else:
                    failed += 1

        return BatchResult(
            total_fetched=len(events),
            processed_count=processed,
            failed_count=failed,
            dead_letter_count=dead_letter
        )

    def run_once(self) -> DispatchCycleResult:
        """
        Execute one full cycle:
        1. Zombie lease recovery (reclaim crashed worker events)
        2. Batch fetch and dispatch
        """
        if not is_control_plane_enabled():
            logger.info("Outbox dispatcher skipped: Control Plane is disabled via kill switch.")
            return DispatchCycleResult()

        recovery_result = self.recovery.recover_zombies()
        batch_result = self.process_batch()

        return DispatchCycleResult(
            recovered_count=recovery_result.recovered_count,
            dead_letter_recovery_count=recovery_result.dead_letter_count,
            processed_count=batch_result.processed_count,
            failed_count=batch_result.failed_count,
            dead_letter_count=batch_result.dead_letter_count
        )
