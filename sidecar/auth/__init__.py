"""
Sidecar authentication package: Ed25519 asymmetric verification and replay defense.
"""

from sidecar.auth.exceptions import (
    SidecarAuthError,
    MissingTokenError,
    InvalidSignatureError,
    TokenExpiredError,
    InvalidClaimsError,
    ReplayAttackError,
)
from sidecar.auth.replay_cache import ReplayCache, global_replay_cache
from sidecar.auth.ed25519 import load_ed25519_public_key, public_key_to_pem
from sidecar.auth.jwt_validator import JWTValidator
from sidecar.auth.middleware import authenticate_agent_run, get_jwt_validator, set_jwt_validator

__all__ = [
    "SidecarAuthError",
    "MissingTokenError",
    "InvalidSignatureError",
    "TokenExpiredError",
    "InvalidClaimsError",
    "ReplayAttackError",
    "ReplayCache",
    "global_replay_cache",
    "load_ed25519_public_key",
    "public_key_to_pem",
    "JWTValidator",
    "authenticate_agent_run",
    "get_jwt_validator",
    "set_jwt_validator",
]
