"""
Thread-safe sliding-window Replay Cache for Sidecar transport security.
Detects duplicate token identifiers (jti) to prevent replay attacks.
"""

import time
import threading
from typing import Dict


class ReplayCache:
    """
    In-memory thread-safe TTL cache storing observed JWT identifiers (jti).
    """

    def __init__(self, default_ttl_seconds: int = 60):
        self.default_ttl_seconds = default_ttl_seconds
        self._cache: Dict[str, float] = {}
        self._lock = threading.Lock()

    def record_and_check(self, jti: str, expires_at: float) -> bool:
        """
        Record a jti and check if it has already been used.
        Returns:
            True if this is the first time the jti is observed (valid, not replayed).
            False if the jti was already seen within its validity window (replay attack).
        """
        now = time.time()
        with self._lock:
            # First purge expired tokens to maintain memory bounds
            self._purge_expired(now)

            if jti in self._cache:
                # Already observed!
                return False

            # Record this jti with its expiration timestamp
            self._cache[jti] = expires_at
            return True

    def _purge_expired(self, now: float) -> None:
        """Purge entries where expires_at <= now. Caller must hold _lock."""
        expired_keys = [k for k, exp in self._cache.items() if exp <= now]
        for k in expired_keys:
            del self._cache[k]

    def size(self) -> int:
        """Return the current number of active cached jti entries."""
        now = time.time()
        with self._lock:
            self._purge_expired(now)
            return len(self._cache)

    def clear(self) -> None:
        """Clear all entries (useful in testing)."""
        with self._lock:
            self._cache.clear()


# Global singleton replay cache
global_replay_cache = ReplayCache()
