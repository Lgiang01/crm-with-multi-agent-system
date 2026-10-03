"""
Authentication exceptions for Sidecar transport security.
"""

from fastapi import HTTPException, status


class SidecarAuthError(HTTPException):
    """Base exception for all sidecar authentication failures."""
    def __init__(self, detail: str, status_code: int = status.HTTP_401_UNAUTHORIZED):
        super().__init__(
            status_code=status_code,
            detail=detail,
            headers={"WWW-Authenticate": "Bearer error=\"invalid_token\""}
        )


class MissingTokenError(SidecarAuthError):
    """Raised when Authorization header is absent or malformed."""
    def __init__(self, detail: str = "Missing or malformed Authorization header"):
        super().__init__(detail=detail, status_code=status.HTTP_401_UNAUTHORIZED)


class InvalidSignatureError(SidecarAuthError):
    """Raised when Ed25519 signature verification fails."""
    def __init__(self, detail: str = "Invalid cryptographic signature"):
        super().__init__(detail=detail, status_code=status.HTTP_401_UNAUTHORIZED)


class TokenExpiredError(SidecarAuthError):
    """Raised when JWT has expired (exp < current time)."""
    def __init__(self, detail: str = "Authentication token has expired"):
        super().__init__(detail=detail, status_code=status.HTTP_401_UNAUTHORIZED)


class InvalidClaimsError(SidecarAuthError):
    """Raised when issuer, audience, or subject mismatch expected values."""
    def __init__(self, detail: str = "Invalid token claims"):
        super().__init__(detail=detail, status_code=status.HTTP_401_UNAUTHORIZED)


class ReplayAttackError(SidecarAuthError):
    """Raised when duplicate jti is detected within the validity window."""
    def __init__(self, detail: str = "Duplicate token identifier (replay attack detected)"):
        super().__init__(detail=detail, status_code=status.HTTP_401_UNAUTHORIZED)
