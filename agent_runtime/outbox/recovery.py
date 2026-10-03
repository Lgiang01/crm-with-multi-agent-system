import datetime
import logging
from dataclasses import dataclass, field
from typing import List, Optional
from django.db import transaction
from django.db.models import Q
from django.utils import timezone

from agent_runtime.models.enums import OutboxStatus
from agent_runtime.models.outbox_event import OutboxEvent
from .backoff import compute_backoff_delay

logger = logging.getLogger(__name__)


@dataclass
class RecoveryResult:
    """
    Summary of zombie lease recovery operations.
    """
    recovered_events: List[OutboxEvent] = field(default_factory=list)
    dead_letter_events: List[OutboxEvent] = field(default_factory=list)
    total_inspected: int = 0

    @property
    def recovered_count(self) -> int:
        return len(self.recovered_events)

    @property
    def dead_letter_count(self) -> int:
        return len(self.dead_letter_events)


class ZombieLeaseRecovery:
    """
    Scans and reclaims outbox events abandoned in LEASED/PROCESSING status
    due to worker crashes or network partition where lease_expires_at < now.

    Increments retry_count, computes exponential backoff with jitter,
    and resets status to PENDING (or DEAD_LETTER if max_retries exceeded).
    """

    def __init__(
        self,
        max_retries: int = 5,
        base_delay: float = 2.0,
        max_delay: float = 300.0,
        batch_size: int = 100
    ):
        self.max_retries = max_retries
        self.base_delay = base_delay
        self.max_delay = max_delay
        self.batch_size = batch_size

    def recover_zombies(self, batch_size: Optional[int] = None) -> RecoveryResult:
        """
        Atomically inspect and recover expired zombie leases using select_for_update(skip_locked=True).
        """
        limit = batch_size or self.batch_size
        now = timezone.now()
        recovered: List[OutboxEvent] = []
        dead_letter: List[OutboxEvent] = []

        with transaction.atomic():
            # Match status in LEASED or legacy/processing variants where lease expired
            zombies = list(
                OutboxEvent.objects.filter(
                    status__in=[OutboxStatus.LEASED, 'PROCESSING']
                ).filter(
                    Q(lease_expires_at__isnull=True) | Q(lease_expires_at__lt=now)
                ).order_by('created_at')
                .select_for_update(skip_locked=True)[:limit]
            )

            for event in zombies:
                event.retry_count += 1
                event.lease_token = None
                event.lease_expires_at = None

                if event.retry_count >= self.max_retries:
                    event.status = OutboxStatus.DEAD_LETTER
                    log_msg = (
                        f"[{now.isoformat()}] Zombie lease expired (worker crash). "
                        f"Reached max retries ({self.max_retries}). Transitioned to DEAD_LETTER."
                    )
                    event.error_log = f"{event.error_log}\n{log_msg}".strip()
                    event.save(update_fields=[
                        'status',
                        'retry_count',
                        'lease_token',
                        'lease_expires_at',
                        'error_log'
                    ])
                    dead_letter.append(event)
                    logger.warning(
                        "Zombie event %s reached max retries (%d) -> DEAD_LETTER",
                        event.event_id,
                        self.max_retries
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
                    log_msg = (
                        f"[{now.isoformat()}] Zombie lease expired (worker crash recovery). "
                        f"Retry #{event.retry_count} scheduled at {event.available_at.isoformat()}."
                    )
                    event.error_log = f"{event.error_log}\n{log_msg}".strip()
                    event.save(update_fields=[
                        'status',
                        'retry_count',
                        'available_at',
                        'lease_token',
                        'lease_expires_at',
                        'error_log'
                    ])
                    recovered.append(event)
                    logger.info(
                        "Zombie event %s recovered to PENDING (retry #%d, backoff %.2fs)",
                        event.event_id,
                        event.retry_count,
                        delay
                    )

        return RecoveryResult(
            recovered_events=recovered,
            dead_letter_events=dead_letter,
            total_inspected=len(zombies)
        )
