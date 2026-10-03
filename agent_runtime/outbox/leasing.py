import datetime
import uuid
from dataclasses import dataclass
from typing import Optional
from django.utils import timezone


@dataclass(frozen=True)
class LeaseInfo:
    """
    Metadata representation of an acquired outbox lease.
    """
    token: str
    expires_at: datetime.datetime
    duration_seconds: int


class SafeLeasing:
    """
    SafeLeasing manages issuing and validating lease tokens with bounded durations.
    Provides unique token generation and lease expiration computation for
    concurrent outbox dispatch workers.
    """

    def __init__(self, default_duration_seconds: int = 60):
        self.default_duration_seconds = max(1, int(default_duration_seconds))

    def generate_token(self, worker_id: Optional[str] = None) -> str:
        """
        Generate a unique lease token (guaranteed <= 64 chars for OutboxEvent.lease_token).
        Format: [worker_id[:31]_]<uuid4_hex[:32]>
        """
        token_uuid = uuid.uuid4().hex
        if worker_id:
            clean_worker = "".join(c for c in worker_id if c.isalnum() or c in "-_")[:31]
            return f"{clean_worker}_{token_uuid[:32]}"[:64]
        return token_uuid

    def compute_expiration(self, duration_seconds: Optional[int] = None) -> datetime.datetime:
        """
        Calculate lease expiration timestamp from current time.
        """
        duration = self.default_duration_seconds if duration_seconds is None else max(1, int(duration_seconds))
        return timezone.now() + datetime.timedelta(seconds=duration)

    def create_lease(
        self,
        duration_seconds: Optional[int] = None,
        worker_id: Optional[str] = None
    ) -> LeaseInfo:
        """
        Create a new LeaseInfo object with a unique token and expiration timestamp.
        """
        duration = self.default_duration_seconds if duration_seconds is None else max(1, int(duration_seconds))
        token = self.generate_token(worker_id=worker_id)
        expires_at = timezone.now() + datetime.timedelta(seconds=duration)
        return LeaseInfo(token=token, expires_at=expires_at, duration_seconds=duration)

    def is_expired(self, lease_expires_at: Optional[datetime.datetime]) -> bool:
        """
        Check if a lease expiration timestamp has passed.
        Returns True if None or <= timezone.now().
        """
        if lease_expires_at is None:
            return True
        return lease_expires_at <= timezone.now()
