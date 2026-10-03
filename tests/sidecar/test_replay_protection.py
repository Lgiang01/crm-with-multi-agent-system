"""
Unit tests for Sidecar token replay protection.
INVAR-P04-02: Transport replay protection via jti sliding window cache.
"""

import time
import uuid
import pytest
from cryptography.hazmat.primitives.asymmetric import ed25519

from sidecar.auth.exceptions import ReplayAttackError
from sidecar.auth.jwt_validator import JWTValidator
from sidecar.auth.replay_cache import ReplayCache
from tests.sidecar.test_auth import create_token


def test_duplicate_jti_is_rejected_as_replay():
    priv = ed25519.Ed25519PrivateKey.generate()
    pub = priv.public_key()
    cache = ReplayCache(default_ttl_seconds=60)
    validator = JWTValidator(public_key=pub, replay_cache=cache)

    run_id = str(uuid.uuid4())
    fixed_jti = str(uuid.uuid4())

    token = create_token(priv, sub=run_id, jti=fixed_jti)

    # First call: valid
    payload = validator.validate_token(token, expected_run_id=run_id)
    assert payload["jti"] == fixed_jti
    assert cache.size() == 1

    # Second call with same token / same jti: must be rejected
    with pytest.raises(ReplayAttackError, match="Duplicate token identifier"):
        validator.validate_token(token, expected_run_id=run_id)


def test_replay_cache_purges_expired_entries():
    cache = ReplayCache()
    now = time.time()

    # Add expired entry
    cache.record_and_check("expired_jti", now - 10)
    # Add active entry
    cache.record_and_check("active_jti", now + 60)

    # Size should purge expired entry
    assert cache.size() == 1
    # Adding expired_jti again should be allowed since it's already expired
    allowed = cache.record_and_check("expired_jti", now + 60)
    assert allowed is True
    assert cache.size() == 2


def test_different_jtis_are_both_accepted():
    priv = ed25519.Ed25519PrivateKey.generate()
    pub = priv.public_key()
    cache = ReplayCache(default_ttl_seconds=60)
    validator = JWTValidator(public_key=pub, replay_cache=cache)

    run_id = str(uuid.uuid4())
    token1 = create_token(priv, sub=run_id, jti=str(uuid.uuid4()))
    token2 = create_token(priv, sub=run_id, jti=str(uuid.uuid4()))

    p1 = validator.validate_token(token1, expected_run_id=run_id)
    p2 = validator.validate_token(token2, expected_run_id=run_id)

    assert p1["jti"] != p2["jti"]
    assert cache.size() == 2
