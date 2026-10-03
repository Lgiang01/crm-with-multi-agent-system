"""
Execution Ledger Module for Agent Runtime (WP4).
Provides atomic claim_and_execute engine, idempotency guards, and ledger exceptions.
"""
from .claim import claim_and_execute
from .exceptions import (
    AlreadyClaimed,
    AmbiguousExecutionError,
    ConflictError,
    IdempotencyReplay,
    LedgerError,
    ProposalNotApproved,
)
from .idempotency import (
    canonical_json_dumps,
    canonical_json_hash,
    check_idempotency_replay,
    format_cached_result,
)

__all__ = [
    'claim_and_execute',
    'check_idempotency_replay',
    'canonical_json_hash',
    'canonical_json_dumps',
    'format_cached_result',
    'LedgerError',
    'ProposalNotApproved',
    'AlreadyClaimed',
    'IdempotencyReplay',
    'AmbiguousExecutionError',
    'ConflictError',
]
