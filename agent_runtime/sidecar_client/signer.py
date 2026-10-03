"""
Ed25519 JWT Signer for Django Control Plane worker.
Generates asymmetric EdDSA tokens to authenticate requests to AI Reasoning Sidecar.
"""

import time
import uuid
from pathlib import Path
from typing import Optional, Union
import jwt
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import ed25519
from django.conf import settings


class SidecarSigner:
    """
    Signs JWTs using an Ed25519 private key for authenticated transport.
    """

    def __init__(
        self,
        private_key_source: Optional[Union[str, Path, bytes]] = None,
        issuer: str = "urn:django:control-plane:worker",
        audience: str = "urn:sidecar:langgraph:reasoning",
        token_ttl_seconds: int = 60,
    ):
        self.issuer = issuer
        self.audience = audience
        self.token_ttl_seconds = token_ttl_seconds

        source = private_key_source or getattr(
            settings, "SIDECAR_WORKER_PRIVATE_KEY_PATH", "sidecar/keys/worker_ed25519.pem"
        )
        self.private_key = self._load_private_key(source)

    def _load_private_key(self, source: Union[str, Path, bytes]) -> ed25519.Ed25519PrivateKey:
        """Load Ed25519 private key from path, PEM string, or bytes."""
        if isinstance(source, (str, Path)):
            path = Path(source)
            if path.is_file():
                pem_bytes = path.read_bytes()
            elif isinstance(source, str) and "BEGIN PRIVATE KEY" in source:
                pem_bytes = source.encode("utf-8")
            else:
                raise FileNotFoundError(f"Ed25519 private key file not found: {source}")
        elif isinstance(source, bytes):
            pem_bytes = source
        else:
            raise TypeError(f"Unsupported private key source type: {type(source)}")

        key = serialization.load_pem_private_key(pem_bytes, password=None)
        if not isinstance(key, ed25519.Ed25519PrivateKey):
            raise ValueError("Provided key is not an Ed25519 private key")
        return key

    def generate_token(self, run_id: Union[str, uuid.UUID], custom_jti: Optional[str] = None) -> str:
        """
        Generate a signed EdDSA JWT for the given run_id.
        """
        now = int(time.time())
        jti = custom_jti or str(uuid.uuid4())

        payload = {
            "iss": self.issuer,
            "aud": self.audience,
            "sub": str(run_id),
            "jti": jti,
            "iat": now,
            "exp": now + self.token_ttl_seconds,
        }

        # Export private key bytes for pyjwt EdDSA encoding
        priv_pem = self.private_key.private_bytes(
            encoding=serialization.Encoding.PEM,
            format=serialization.PrivateFormat.PKCS8,
            encryption_algorithm=serialization.NoEncryption(),
        )

        return jwt.encode(payload, priv_pem, algorithm="EdDSA")
