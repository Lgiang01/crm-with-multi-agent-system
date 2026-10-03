"""
Unit tests for Sidecar Ed25519 asymmetric authentication & transport security.
"""

import time
import uuid
import pytest
import jwt
from cryptography.hazmat.primitives.asymmetric import ed25519
from cryptography.hazmat.primitives import serialization

from sidecar.auth.ed25519 import load_ed25519_public_key, public_key_to_pem
from sidecar.auth.exceptions import (
    InvalidClaimsError,
    InvalidSignatureError,
    MissingTokenError,
    TokenExpiredError,
)
from sidecar.auth.jwt_validator import JWTValidator
from sidecar.auth.replay_cache import ReplayCache


@pytest.fixture
def keypair():
    """Generate ephemeral Ed25519 keypair for test."""
    private_key = ed25519.Ed25519PrivateKey.generate()
    public_key = private_key.public_key()
    return private_key, public_key


@pytest.fixture
def attacker_keypair():
    """Generate separate keypair simulating unauthorized client."""
    private_key = ed25519.Ed25519PrivateKey.generate()
    public_key = private_key.public_key()
    return private_key, public_key


@pytest.fixture
def replay_cache():
    return ReplayCache(default_ttl_seconds=60)


@pytest.fixture
def validator(keypair, replay_cache):
    _, public_key = keypair
    return JWTValidator(
        public_key=public_key,
        expected_issuer="urn:django:control-plane:worker",
        expected_audience="urn:sidecar:langgraph:reasoning",
        replay_cache=replay_cache,
    )


def create_token(
    private_key,
    sub: str,
    iss: str = "urn:django:control-plane:worker",
    aud: str = "urn:sidecar:langgraph:reasoning",
    exp_delta: int = 60,
    jti: str = None,
):
    now = int(time.time())
    payload = {
        "iss": iss,
        "aud": aud,
        "sub": sub,
        "jti": jti or str(uuid.uuid4()),
        "iat": now,
        "exp": now + exp_delta,
    }
    priv_pem = private_key.private_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PrivateFormat.PKCS8,
        encryption_algorithm=serialization.NoEncryption(),
    )
    return jwt.encode(payload, priv_pem, algorithm="EdDSA")


def test_valid_token_decodes_successfully(keypair, validator):
    private_key, _ = keypair
    run_id = str(uuid.uuid4())
    token = create_token(private_key, sub=run_id)

    payload = validator.validate_token(token, expected_run_id=run_id)
    assert payload["sub"] == run_id
    assert payload["iss"] == "urn:django:control-plane:worker"
    assert payload["aud"] == "urn:sidecar:langgraph:reasoning"
    assert "jti" in payload


def test_invalid_signature_raises_error(keypair, attacker_keypair, validator):
    attacker_priv, _ = attacker_keypair
    run_id = str(uuid.uuid4())
    # Attacker signs token with untrusted key
    token = create_token(attacker_priv, sub=run_id)

    with pytest.raises(InvalidSignatureError):
        validator.validate_token(token, expected_run_id=run_id)


def test_expired_token_raises_error(keypair, validator):
    private_key, _ = keypair
    run_id = str(uuid.uuid4())
    # Token expired 10 seconds ago
    token = create_token(private_key, sub=run_id, exp_delta=-10)

    with pytest.raises(TokenExpiredError):
        validator.validate_token(token, expected_run_id=run_id)


def test_invalid_issuer_raises_error(keypair, validator):
    private_key, _ = keypair
    run_id = str(uuid.uuid4())
    token = create_token(private_key, sub=run_id, iss="urn:attacker:fake:issuer")

    with pytest.raises(InvalidClaimsError):
        validator.validate_token(token, expected_run_id=run_id)


def test_invalid_audience_raises_error(keypair, validator):
    private_key, _ = keypair
    run_id = str(uuid.uuid4())
    token = create_token(private_key, sub=run_id, aud="urn:wrong:audience")

    with pytest.raises(InvalidClaimsError):
        validator.validate_token(token, expected_run_id=run_id)


def test_mismatched_run_id_subject_raises_error(keypair, validator):
    private_key, _ = keypair
    run_id = str(uuid.uuid4())
    other_run_id = str(uuid.uuid4())
    token = create_token(private_key, sub=run_id)

    with pytest.raises(InvalidClaimsError, match="Token subject .* does not match"):
        validator.validate_token(token, expected_run_id=other_run_id)


def test_public_key_to_pem_and_reload(keypair):
    _, public_key = keypair
    pem_bytes = public_key_to_pem(public_key)
    assert b"BEGIN PUBLIC KEY" in pem_bytes

    reloaded = load_ed25519_public_key(pem_bytes)
    assert isinstance(reloaded, ed25519.Ed25519PublicKey)
