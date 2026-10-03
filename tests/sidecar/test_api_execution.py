"""
End-to-end integration tests for FastAPI sidecar execution endpoint.
Verifies Ed25519 transport auth, DTO validation, and ResponseDTO structure.
"""

import uuid
from cryptography.hazmat.primitives.asymmetric import ed25519
from fastapi.testclient import TestClient

from sidecar.auth import JWTValidator, set_jwt_validator
from sidecar.auth.replay_cache import ReplayCache
from sidecar.main import app
from tests.sidecar.test_auth import create_token


def test_api_execute_agent_run_success():
    # Setup test keypair and validator
    priv = ed25519.Ed25519PrivateKey.generate()
    pub = priv.public_key()
    validator = JWTValidator(public_key=pub, replay_cache=ReplayCache())
    set_jwt_validator(validator)

    client = TestClient(app)
    run_id = uuid.uuid4()
    token = create_token(priv, sub=str(run_id))

    payload = {
        "run_id": str(run_id),
        "agent_type": "OPERATIONS",
        "prompt": "Create reconciliation task",
        "context": {
            "target_id": "deal-101",
            "actor_role": "operator",
            "sanitized_attributes": {"deal_id": "101"},
        },
        "budget": {
            "max_steps": 10,
            "tool_budget": 5,
            "token_ceiling": 15000,
        },
    }

    response = client.post(
        f"/v1/agent-runs/{run_id}",
        json=payload,
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 200, response.text
    data = response.json()
    assert data["run_id"] == str(run_id)
    assert data["execution_state"] == "COMPLETED"
    assert len(data["proposals"]) == 1
    assert data["proposals"][0]["action_key"] == "tasks.create_task"
    assert len(data["steps"]) >= 3


def test_api_execute_unauthorized_missing_token():
    client = TestClient(app)
    run_id = uuid.uuid4()

    response = client.post(
        f"/v1/agent-runs/{run_id}",
        json={"run_id": str(run_id)},
    )
    assert response.status_code == 401


def test_api_execute_run_id_mismatch_400():
    priv = ed25519.Ed25519PrivateKey.generate()
    pub = priv.public_key()
    validator = JWTValidator(public_key=pub, replay_cache=ReplayCache())
    set_jwt_validator(validator)

    client = TestClient(app)
    path_run_id = uuid.uuid4()
    body_run_id = uuid.uuid4()
    token = create_token(priv, sub=str(path_run_id))

    payload = {
        "run_id": str(body_run_id),  # Mismatch with path_run_id
        "agent_type": "KNOWLEDGE_RETRIEVAL",
        "prompt": "Test mismatch",
        "context": {"sanitized_attributes": {}},
        "budget": {},
    }

    response = client.post(
        f"/v1/agent-runs/{path_run_id}",
        json=payload,
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 400
    assert "does not match" in response.text


def test_api_execute_unknown_fields_fail_closed_422():
    priv = ed25519.Ed25519PrivateKey.generate()
    pub = priv.public_key()
    validator = JWTValidator(public_key=pub, replay_cache=ReplayCache())
    set_jwt_validator(validator)

    client = TestClient(app)
    run_id = uuid.uuid4()
    token = create_token(priv, sub=str(run_id))

    payload = {
        "run_id": str(run_id),
        "agent_type": "KNOWLEDGE_RETRIEVAL",
        "prompt": "Test unknown",
        "context": {"sanitized_attributes": {}},
        "budget": {},
        "malicious_injected_field": "exploit",  # Forbidden by extra='forbid'
    }

    response = client.post(
        f"/v1/agent-runs/{run_id}",
        json=payload,
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 422
    assert "extra_forbidden" in response.text
