"""
Exceptions for Agent Runtime Execution Ledger.
"""


class LedgerError(Exception):
    """Base exception for all Execution Ledger errors."""
    pass


class ProposalNotApproved(LedgerError):
    """Raised when proposal is not in an approved/allow_bounded state."""
    pass


class AlreadyClaimed(LedgerError):
    """Raised when proposal is actively claimed by another worker."""
    def __init__(self, message: str, claim_token: str = '', expires_at=None):
        super().__init__(message)
        self.claim_token = claim_token
        self.expires_at = expires_at


class IdempotencyReplay(LedgerError):
    """Raised or used to signal that an execution has already completed and is replayed."""
    def __init__(self, message: str, result: dict = None, invocation_id=None):
        super().__init__(message)
        self.result = result or {}
        self.invocation_id = invocation_id


class AmbiguousExecutionError(LedgerError):
    """Raised when execution status cannot be determined unambiguously."""
    pass


class ConflictError(LedgerError):
    """Raised when concurrency, stale revision, or state conflict occurs."""
    pass
