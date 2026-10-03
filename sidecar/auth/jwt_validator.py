"""
JWT validator for Sidecar using Ed25519 asymmetric signature and replay protection.
"""

import time
from typing import Any, Dict, Optional
import jwt
from cryptography.hazmat.primitives.asymmetric import ed25519

from sidecar.auth.exceptions import (
    InvalidClaimsError,
    InvalidSignatureError,
    ReplayAttackError,
    TokenExpiredError,
)
from sidecar.auth.replay_cache import ReplayCache, global_replay_cache
from sidecar.config import settings


class JWTValidator:
    """
    Validates Ed25519-signed JWT tokens presented by Django workers.
    """

    def __init__(
        self,
        public_key: ed25519.Ed25519PublicKey,
        expected_issuer: Optional[str] = None,
        expected_audience: Optional[str] = None,
        replay_cache: Optional[ReplayCache] = None,
    ):
        self.public_key = public_key
        self.expected_issuer = expected_issuer or settings.AUTH_EXPECTED_ISSUER
        self.expected_audience = expected_audience or settings.AUTH_EXPECTED_AUDIENCE
        self.replay_cache = replay_cache or global_replay_cache

    def validate_token(self, token: str, expected_run_id: Optional[str] = None) -> Dict[str, Any]:
        """
        Validate JWT token signature, claims, expiration, and replay identifier.

        Returns decoded payload if completely valid.
        Raises specific SidecarAuthError subclass on any failure.
        """
        try:
            payload = jwt.decode(
                token,
                self.public_key,
                algorithms=["EdDSA"],
                options={
                    "verify_signature": True,
                    "verify_exp": True,
                    "require": ["iss", "aud", "sub", "exp", "iat", "jti"],
                },
                issuer=self.expected_issuer,
                audience=self.expected_audience,
            )
        except jwt.ExpiredSignatureError as e:
            raise TokenExpiredError(f"Token expired: {e}") from e
        except jwt.InvalidSignatureError as e:
            raise InvalidSignatureError(f"Signature mismatch: {e}") from e
        except jwt.InvalidIssuerError as e:
            raise InvalidClaimsError(f"Invalid issuer: {e}") from e
        except jwt.InvalidAudienceError as e:
            raise InvalidClaimsError(f"Invalid audience: {e}") from e
        except jwt.MissingRequiredClaimError as e:
            raise InvalidClaimsError(f"Missing required claim: {e}") from e
        except jwt.PyJWTError as e:
            raise InvalidClaimsError(f"Malformed or invalid token: {e}") from e

        # Validate subject (run_id) matches the endpoint path parameter
        if expected_run_id and payload.get("sub") != str(expected_run_id):
            raise InvalidClaimsError(
                f"Token subject '{payload.get('sub')}' does not match target run_id '{expected_run_id}'"
            )

        # Check replay protection
        jti = payload.get("jti")
        exp = payload.get("exp", time.time() + 60)
        if not self.replay_cache.record_and_check(jti, float(exp)):
            raise ReplayAttackError(f"Duplicate token identifier (replay attack detected): {jti}")

        return payload
