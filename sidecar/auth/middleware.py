"""
FastAPI dependencies and middleware for Sidecar transport authentication.
"""

from typing import Any, Dict, Optional
from pathlib import Path
from fastapi import Header, Path as FastApiPath, Depends
from cryptography.hazmat.primitives.asymmetric import ed25519

from sidecar.auth.ed25519 import load_ed25519_public_key
from sidecar.auth.exceptions import MissingTokenError
from sidecar.auth.jwt_validator import JWTValidator
from sidecar.config import settings

_cached_validator: Optional[JWTValidator] = None


def get_jwt_validator() -> JWTValidator:
    """Singleton getter for JWTValidator with configured Ed25519 public key."""
    global _cached_validator
    if _cached_validator is None:
        key_path = Path(settings.AUTH_PUBLIC_KEY_PATH)
        if not key_path.exists():
            # For development/testing if key file doesn't exist, we can't authenticate requests
            raise RuntimeError(
                f"Ed25519 public key not found at {key_path}. "
                "Run sidecar key generator or configure AUTH_PUBLIC_KEY_PATH."
            )
        pub_key = load_ed25519_public_key(key_path)
        _cached_validator = JWTValidator(public_key=pub_key)
    return _cached_validator


def set_jwt_validator(validator: JWTValidator) -> None:
    """Explicitly inject a validator (used in test fixtures)."""
    global _cached_validator
    _cached_validator = validator


def authenticate_agent_run(
    run_id: str = FastApiPath(..., description="UUID of the AgentRun being executed"),
    authorization: Optional[str] = Header(None, alias="Authorization"),
    validator: JWTValidator = Depends(get_jwt_validator),
) -> Dict[str, Any]:
    """
    FastAPI dependency validating that the incoming HTTP request is authenticated
    by Django control-plane worker via Ed25519-signed JWT for the given run_id.
    """
    if not authorization:
        raise MissingTokenError("Authorization header is required")

    parts = authorization.split()
    if len(parts) != 2 or parts[0].lower() != "bearer":
        raise MissingTokenError("Authorization header must follow 'Bearer <token>' format")

    token = parts[1]
    return validator.validate_token(token, expected_run_id=run_id)
