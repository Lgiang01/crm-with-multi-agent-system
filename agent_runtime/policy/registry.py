"""
Static Action Registry for Agent 0 Policy Engine.
Provides deterministic, immutable definitions of allowable AI actions, their risk tiers,
and authorization requirements.
"""
from dataclasses import dataclass, field
from typing import Dict, Optional, Tuple
from agent_runtime.models.enums import RiskTier


@dataclass(frozen=True)
class ActionDefinition:
    """
    Immutable specification of an allowable AI action.
    """
    action_key: str
    risk_tier: str  # RiskTier value: LOW, MEDIUM, HIGH, CRITICAL
    target_model_name: Optional[str] = None
    required_permissions: Tuple[str, ...] = ()
    requires_evidence: bool = True
    description: str = ''


# Static, version-controlled action registry
STATIC_ACTION_REGISTRY: Dict[str, ActionDefinition] = {
    'request.convert': ActionDefinition(
        action_key='request.convert',
        risk_tier=RiskTier.HIGH,
        target_model_name='crm.Request',
        required_permissions=('crm.change_request', 'crm.add_deal'),
        requires_evidence=True,
        description='Convert an open Request to a Deal with product attachments',
    ),
    'deal.update_stage': ActionDefinition(
        action_key='deal.update_stage',
        risk_tier=RiskTier.MEDIUM,
        target_model_name='crm.Deal',
        required_permissions=('crm.change_deal',),
        requires_evidence=True,
        description='Advance or transition Deal stage within same department',
    ),
    'deal.close': ActionDefinition(
        action_key='deal.close',
        risk_tier=RiskTier.HIGH,
        target_model_name='crm.Deal',
        required_permissions=('crm.change_deal',),
        requires_evidence=True,
        description='Close Deal with won or lost reason code',
    ),
    'task.create': ActionDefinition(
        action_key='task.create',
        risk_tier=RiskTier.LOW,
        target_model_name='tasks.Task',
        required_permissions=('tasks.add_task',),
        requires_evidence=False,
        description='Create a task or follow-up subtask',
    ),
}

# Aliases for canonical service keys
STATIC_ACTION_REGISTRY['crm.convert_request'] = STATIC_ACTION_REGISTRY['request.convert']
STATIC_ACTION_REGISTRY['crm.update_deal_stage'] = STATIC_ACTION_REGISTRY['deal.update_stage']
STATIC_ACTION_REGISTRY['CRM_UPDATE_DEAL_STAGE'] = STATIC_ACTION_REGISTRY['deal.update_stage']

# Deal Close Action Definition with CRITICAL risk tier (INVAR-P10-03 & INVAR-P10-06)
DEAL_CLOSE_DEF = ActionDefinition(
    action_key='CRM_CLOSE_DEAL',
    risk_tier=RiskTier.CRITICAL,
    target_model_name='crm.Deal',
    required_permissions=('crm.change_deal',),
    requires_evidence=True,
    description='Close Deal with won or lost reason code (Mandatory Dual-Approval)',
)
STATIC_ACTION_REGISTRY['deal.close'] = DEAL_CLOSE_DEF
STATIC_ACTION_REGISTRY['crm.close_deal'] = DEAL_CLOSE_DEF
STATIC_ACTION_REGISTRY['CRM_CLOSE_DEAL'] = DEAL_CLOSE_DEF

STATIC_ACTION_REGISTRY['tasks.create_task'] = STATIC_ACTION_REGISTRY['task.create']

# Public reference
STATIC_ACTION_REGISTRY: Dict[str, ActionDefinition] = STATIC_ACTION_REGISTRY

static_action_registry: Dict[str, ActionDefinition] = STATIC_ACTION_REGISTRY


def get_action_definition(action_key: str) -> Optional[ActionDefinition]:
    """Retrieve action definition from static registry."""
    return static_action_registry.get(action_key)
