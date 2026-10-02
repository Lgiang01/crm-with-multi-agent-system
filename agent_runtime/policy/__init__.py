"""
Agent 0 Deterministic Policy Engine Module.
"""
from .deny_list import STATIC_DENY_MUTATIONS, is_static_denied
from .actor_context import ActorContext, check_actor_permission
from .registry import ActionDefinition, STATIC_ACTION_REGISTRY, static_action_registry, get_action_definition
from .exceptions import (
    PolicyEngineError,
    PolicyBlockedError,
    StaleRevisionError,
    ActionRegistryError,
    PermissionDeniedError,
    TargetNotFoundError,
    EvidenceMissingError,
    EvaluationAmbiguityError,
)
from .engine import PolicyEvaluator

__all__ = [
    'STATIC_DENY_MUTATIONS',
    'is_static_denied',
    'ActorContext',
    'check_actor_permission',
    'ActionDefinition',
    'STATIC_ACTION_REGISTRY',
    'static_action_registry',
    'get_action_definition',
    'PolicyEngineError',
    'PolicyBlockedError',
    'StaleRevisionError',
    'ActionRegistryError',
    'PermissionDeniedError',
    'TargetNotFoundError',
    'EvidenceMissingError',
    'EvaluationAmbiguityError',
    'PolicyEvaluator',
]
