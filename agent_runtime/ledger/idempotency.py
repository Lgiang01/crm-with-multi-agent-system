"""
Idempotency Utilities for Execution Ledger (WP4).
Enforces INVAR-03: (actor, idempotency_key_hash) uniqueness and double-click protection.
"""
import hashlib
import json
from typing import Any, Dict, Optional, Tuple

from agent_runtime.models.enums import LedgerStatus
from agent_runtime.models.tool_invocation import ToolInvocation


def canonical_json_dumps(data: Any) -> str:
    """
    Serializes data to canonical JSON string with sorted keys,
    compact separators, and string representations for non-JSON natives.
    """
    return json.dumps(data, sort_keys=True, separators=(',', ':'), default=str)


def canonical_json_hash(data: Any) -> str:
    """
    Computes deterministic SHA-256 hash of canonically serialized JSON data.
    """
    if isinstance(data, bytes):
        payload = data
    elif isinstance(data, str):
        payload = data.encode('utf-8')
    else:
        payload = canonical_json_dumps(data).encode('utf-8')
    return hashlib.sha256(payload).hexdigest()


def format_cached_result(invocation: ToolInvocation) -> Dict[str, Any]:
    """
    Constructs standardized response payload from a completed ToolInvocation.
    """
    outbox_id = None
    if invocation.outbox_event_id:
        outbox_id = str(invocation.outbox_event_id)

    return {
        'status': invocation.status,
        'success': invocation.status == LedgerStatus.COMPLETED,
        'result': invocation.result_payload,
        'result_payload': invocation.result_payload,
        'result_hash': invocation.result_payload_hash,
        'result_payload_hash': invocation.result_payload_hash,
        'outbox_event_id': outbox_id,
        'invocation_id': str(invocation.id),
        'meta': {
            'replayed': True,
            'cached': True,
            'completed_at': invocation.completed_at.isoformat() if invocation.completed_at else None,
        },
    }


def check_idempotency_replay(
    proposal_id: Any,
    idempotency_key: Optional[str] = None
) -> Tuple[bool, Optional[ToolInvocation]]:
    """
    Step 1 non-locking check for existing completed execution.
    Returns (True, invocation) if invocation is already COMPLETED.
    """
    invocation = ToolInvocation.objects.filter(
        proposal_id=proposal_id,
        status=LedgerStatus.COMPLETED
    ).select_related('proposal', 'run', 'outbox_event').first()

    if invocation is not None:
        return True, invocation

    return False, None
