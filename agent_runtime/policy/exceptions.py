"""
Agent 0 Policy Engine Exceptions.
"""
from typing import Any, Dict, Optional


class PolicyEngineError(Exception):
    """Base exception for policy engine errors."""
    def __init__(self, message: str, reason_code: str = 'POLICY_ERROR', details: Optional[Dict[str, Any]] = None):
        super().__init__(message)
        self.message = message
        self.reason_code = reason_code
        self.details = details or {}


class PolicyBlockedError(PolicyEngineError):
    """Raised when an action is explicitly blocked by policy."""
    def __init__(self, message: str, reason_code: str = 'POLICY_BLOCKED', details: Optional[Dict[str, Any]] = None):
        super().__init__(message, reason_code=reason_code, details=details)


class StaleRevisionError(PolicyEngineError):
    """Raised when expected_revision does not match the current entity revision (REQ-04)."""
    def __init__(self, message: str, reason_code: str = 'STALE_REVISION', details: Optional[Dict[str, Any]] = None):
        super().__init__(message, reason_code=reason_code, details=details)


class ActionRegistryError(PolicyEngineError):
    """Raised when an action_key is missing or invalid in static_action_registry."""
    def __init__(self, message: str, reason_code: str = 'UNKNOWN_ACTION', details: Optional[Dict[str, Any]] = None):
        super().__init__(message, reason_code=reason_code, details=details)


class PermissionDeniedError(PolicyEngineError):
    """Raised when actor does not have authority to execute the action (PERM-01, PERM-02, PERM-03)."""
    def __init__(self, message: str, reason_code: str = 'PERMISSION_DENIED', details: Optional[Dict[str, Any]] = None):
        super().__init__(message, reason_code=reason_code, details=details)


class TargetNotFoundError(PolicyEngineError):
    """Raised when the target entity cannot be found or resolved."""
    def __init__(self, message: str, reason_code: str = 'TARGET_NOT_FOUND', details: Optional[Dict[str, Any]] = None):
        super().__init__(message, reason_code=reason_code, details=details)


class EvidenceMissingError(PolicyEngineError):
    """Raised when required evidence is missing from the proposal or context."""
    def __init__(self, message: str, reason_code: str = 'EVIDENCE_MISSING', details: Optional[Dict[str, Any]] = None):
        super().__init__(message, reason_code=reason_code, details=details)


class EvaluationAmbiguityError(PolicyEngineError):
    """Raised when evaluation fails closed due to ambiguity or internal error (INVAR-05)."""
    def __init__(self, message: str, reason_code: str = 'SYSTEM_AMBIGUITY', details: Optional[Dict[str, Any]] = None):
        super().__init__(message, reason_code=reason_code, details=details)
