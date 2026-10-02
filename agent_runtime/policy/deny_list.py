"""
Agent 0 Static Deny Mutations List.
Strictly forbidden mutations for AI agents. No prompt, role, or approval can bypass this list.
"""
from typing import Final

# 10 forbidden mutations that agents can NEVER perform under any circumstances
STATIC_DENY_MUTATIONS: Final[frozenset[str]] = frozenset({
    'crm.delete_deal',
    'crm.delete_contact',
    'crm.delete_company',
    'crm.delete_request',
    'crm.merge_counterparty',
    'crm.send_mass_mail',
    'crm.alter_payment_status',
    'crm.raw_sql_execution',
    'auth.alter_permissions',
    'auth.create_user',
})


def is_static_denied(action_key: str) -> bool:
    """Return True if action_key is in the static deny list."""
    return action_key in STATIC_DENY_MUTATIONS
