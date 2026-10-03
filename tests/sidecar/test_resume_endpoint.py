"""
Integration tests for Sidecar HITL Resume Endpoint (WP4).
POST /v1/agent-runs/{run_id}/resume
Verifies Ed25519 transport authentication, replay protection, DTO fail-closed validation,
graph resumption, and idempotent re-resumption.
"""

import uuid
from cryptography.hazmat.primitives.asymmetric import ed25519
from fastapi.testclient import TestClient

from sidecar.auth import JWTValidator, set_jwt_validator
from sidecar.auth.replay_cache import ReplayCache
from sidecar.main import app
from tests.sidecar.test_auth import create_token


def test_resume_endpoint_approved_success():
    """Verify resuming an interrupted run with APPROVED decision."""
    priv = ed25519.Ed25519PrivateKey.generate()
    pub = priv.public_key()
    validator = JWTValidator(public_key=pub, replay_cache=ReplayCache())
    set_jwt_validator(validator)

    client = TestClient(app)
    run_id = uuid.uuid4()

    # 1. Execute run that enters WAITING_HUMAN
    init_token = create_token(priv, sub=str(run_id))
    init_payload = {
        "run_id": str(run_id),
        "agent_type": "SALES_OUTREACH",
        "prompt": "Prepare outreach to lead",
        "context": {
            "target_id": "lead-01",
            "actor_role": "operator",
            "sanitized_attributes": {},
        },
        "budget": {
            "max_steps": 10,
            "tool_budget": 5,
            "token_ceiling": 15000,
        },
    }

    init_resp = client.post(
        f"/v1/agent-runs/{run_id}",
        json=init_payload,
        headers={"Authorization": f"Bearer {init_token}"},
    )
    assert init_resp.status_code == 200, init_resp.text
    init_data = init_resp.json()
    assert init_data["execution_state"] == "WAITING_HUMAN"
    proposal_id = init_data["proposals"][0]["proposal_id"]

    # 2. Resume with APPROVED decision and a NEW JTI token
    resume_token = create_token(priv, sub=str(run_id), jti=str(uuid.uuid4()))
    resume_payload = {
        "run_id": str(run_id),
        "proposal_id": proposal_id,
        "tool_call_id": "call-101",
        "decision": "APPROVED",
        "ledger_status": "CLAIMED",
        "result_payload": {"deal_id": 502, "status": "CONVERTED"},
    }

    resume_resp = client.post(
        f"/v1/agent-runs/{run_id}/resume",
        json=resume_payload,
        headers={"Authorization": f"Bearer {resume_token}"},
    )
    assert resume_resp.status_code == 200, resume_resp.text
    resume_data = resume_resp.json()
    assert resume_data["run_id"] == str(run_id)
    assert resume_data["execution_state"] == "COMPLETED"
    step_names = [s["node_name"] for s in resume_data["steps"]]
    assert "handle_resume" in step_names
    assert "render_response" in step_names


def test_resume_endpoint_rejected_success():
    """Verify resuming an interrupted run with REJECTED decision."""
    priv = ed25519.Ed25519PrivateKey.generate()
    pub = priv.public_key()
    validator = JWTValidator(public_key=pub, replay_cache=ReplayCache())
    set_jwt_validator(validator)

    client = TestClient(app)
    run_id = uuid.uuid4()

    # 1. Execute run that enters WAITING_HUMAN
    init_token = create_token(priv, sub=str(run_id))
    init_payload = {
        "run_id": str(run_id),
        "agent_type": "SALES_OUTREACH",
        "prompt": "Create cold contact email",
        "context": {"sanitized_attributes": {}},
        "budget": {},
    }
    init_resp = client.post(
        f"/v1/agent-runs/{run_id}",
        json=init_payload,
        headers={"Authorization": f"Bearer {init_token}"},
    )
    assert init_resp.status_code == 200
    proposal_id = init_resp.json()["proposals"][0]["proposal_id"]

    # 2. Resume with REJECTED decision
    resume_token = create_token(priv, sub=str(run_id), jti=str(uuid.uuid4()))
    resume_payload = {
        "run_id": str(run_id),
        "proposal_id": proposal_id,
        "tool_call_id": "call-102",
        "decision": "REJECTED",
        "rejection_reason": "Outreach denied by human manager",
    }
    resume_resp = client.post(
        f"/v1/agent-runs/{run_id}/resume",
        json=resume_payload,
        headers={"Authorization": f"Bearer {resume_token}"},
    )
    assert resume_resp.status_code == 200, resume_resp.text
    resume_data = resume_resp.json()
    assert resume_data["execution_state"] == "CANCELLED"
    assert "Outreach denied by human manager" in resume_data["output_text"]


def test_resume_endpoint_idempotent():
    """Verify duplicate resume calls return identical cached terminal response."""
    priv = ed25519.Ed25519PrivateKey.generate()
    pub = priv.public_key()
    validator = JWTValidator(public_key=pub, replay_cache=ReplayCache())
    set_jwt_validator(validator)

    client = TestClient(app)
    run_id = uuid.uuid4()

    # Initial run
    init_token = create_token(priv, sub=str(run_id))
    init_resp = client.post(
        f"/v1/agent-runs/{run_id}",
        json={
            "run_id": str(run_id),
            "agent_type": "SALES_OUTREACH",
            "prompt": "Test idempotent resume",
            "context": {"sanitized_attributes": {}},
            "budget": {},
        },
        headers={"Authorization": f"Bearer {init_token}"},
    )
    proposal_id = init_resp.json()["proposals"][0]["proposal_id"]

    # First resume
    token1 = create_token(priv, sub=str(run_id), jti=str(uuid.uuid4()))
    resume_payload = {
        "run_id": str(run_id),
        "proposal_id": proposal_id,
        "tool_call_id": "call-103",
        "decision": "APPROVED",
        "result_payload": {"deal_id": 999},
    }
    resp1 = client.post(
        f"/v1/agent-runs/{run_id}/resume",
        json=resume_payload,
        headers={"Authorization": f"Bearer {token1}"},
    )
    assert resp1.status_code == 200
    data1 = resp1.json()
    assert data1["execution_state"] == "COMPLETED"

    # Second resume with NEW fresh JTI
    token2 = create_token(priv, sub=str(run_id), jti=str(uuid.uuid4()))
    resp2 = client.post(
        f"/v1/agent-runs/{run_id}/resume",
        json=resume_payload,
        headers={"Authorization": f"Bearer {token2}"},
    )
    assert resp2.status_code == 200
    data2 = resp2.json()
    assert data2["execution_state"] == "COMPLETED"
    assert data2["run_id"] == data1["run_id"]
    assert len(data2["steps"]) == len(data1["steps"])


def test_resume_endpoint_unauthorized_missing_token():
    """Verify missing authorization header returns 401."""
    client = TestClient(app)
    run_id = uuid.uuid4()
    resp = client.post(
        f"/v1/agent-runs/{run_id}/resume",
        json={
            "run_id": str(run_id),
            "proposal_id": str(uuid.uuid4()),
            "tool_call_id": "call-1",
            "decision": "APPROVED",
        },
    )
    assert resp.status_code == 401


def test_resume_endpoint_replay_token_rejected():
    """Verify reusing a JWT token (same JTI) raises 401 Replay Attack."""
    priv = ed25519.Ed25519PrivateKey.generate()
    pub = priv.public_key()
    validator = JWTValidator(public_key=pub, replay_cache=ReplayCache())
    set_jwt_validator(validator)

    client = TestClient(app)
    run_id = uuid.uuid4()
    reused_jti = str(uuid.uuid4())
    token = create_token(priv, sub=str(run_id), jti=reused_jti)

    # First call with this token (even if 404, JTI is recorded)
    client.post(
        f"/v1/agent-runs/{run_id}/resume",
        json={
            "run_id": str(run_id),
            "proposal_id": str(uuid.uuid4()),
            "tool_call_id": "call-1",
            "decision": "APPROVED",
        },
        headers={"Authorization": f"Bearer {token}"},
    )

    # Second call with identical token -> Replay detected
    resp = client.post(
        f"/v1/agent-runs/{run_id}/resume",
        json={
            "run_id": str(run_id),
            "proposal_id": str(uuid.uuid4()),
            "tool_call_id": "call-1",
            "decision": "APPROVED",
        },
        headers={"Authorization": f"Bearer {token}"},
    )
    assert resp.status_code == 401
    assert "replay" in resp.text.lower()


def test_resume_endpoint_run_id_mismatch_400():
    """Verify mismatched run_id in URL path vs body returns 400 Bad Request."""
    priv = ed25519.Ed25519PrivateKey.generate()
    pub = priv.public_key()
    validator = JWTValidator(public_key=pub, replay_cache=ReplayCache())
    set_jwt_validator(validator)

    client = TestClient(app)
    path_run_id = uuid.uuid4()
    body_run_id = uuid.uuid4()
    token = create_token(priv, sub=str(path_run_id), jti=str(uuid.uuid4()))

    resp = client.post(
        f"/v1/agent-runs/{path_run_id}/resume",
        json={
            "run_id": str(body_run_id),
            "proposal_id": str(uuid.uuid4()),
            "tool_call_id": "call-1",
            "decision": "APPROVED",
        },
        headers={"Authorization": f"Bearer {token}"},
    )
    assert resp.status_code == 400
    assert "does not match" in resp.text


def test_resume_endpoint_unknown_fields_fail_closed_422():
    """Verify extra unknown fields are rejected with 422 (fail-closed, extra='forbid')."""
    priv = ed25519.Ed25519PrivateKey.generate()
    pub = priv.public_key()
    validator = JWTValidator(public_key=pub, replay_cache=ReplayCache())
    set_jwt_validator(validator)

    client = TestClient(app)
    run_id = uuid.uuid4()
    token = create_token(priv, sub=str(run_id), jti=str(uuid.uuid4()))

    resp = client.post(
        f"/v1/agent-runs/{run_id}/resume",
        json={
            "run_id": str(run_id),
            "proposal_id": str(uuid.uuid4()),
            "tool_call_id": "call-1",
            "decision": "APPROVED",
            "unexpected_injected_field": "attacker_input",
        },
        headers={"Authorization": f"Bearer {token}"},
    )
    assert resp.status_code == 422
    assert "extra_forbidden" in resp.text


def test_resume_endpoint_not_found_404():
    """Verify resuming an unrecorded run_id returns 404."""
    priv = ed25519.Ed25519PrivateKey.generate()
    pub = priv.public_key()
    validator = JWTValidator(public_key=pub, replay_cache=ReplayCache())
    set_jwt_validator(validator)

    client = TestClient(app)
    run_id = uuid.uuid4()
    token = create_token(priv, sub=str(run_id), jti=str(uuid.uuid4()))

    resp = client.post(
        f"/v1/agent-runs/{run_id}/resume",
        json={
            "run_id": str(run_id),
            "proposal_id": str(uuid.uuid4()),
            "tool_call_id": "call-1",
            "decision": "APPROVED",
        },
        headers={"Authorization": f"Bearer {token}"},
    )
    assert resp.status_code == 404
    assert "not found in checkpointer" in resp.text
