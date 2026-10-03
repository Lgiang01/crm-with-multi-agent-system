"""
Unit tests for Django Control Plane SidecarClient and Ed25519 SidecarSigner.
"""

import time
import uuid
from unittest.mock import MagicMock, patch
import pytest
import httpx
from django.test import SimpleTestCase, override_settings

from agent_runtime.sidecar_client.client import (
    SidecarClient,
    SidecarClientError,
    SidecarConnectionError,
    SidecarKillSwitchActiveError,
    SidecarResponseError,
    SidecarTimeoutError,
)
from agent_runtime.sidecar_client.signer import SidecarSigner
from sidecar.auth.jwt_validator import JWTValidator


class SidecarClientTestCase(SimpleTestCase):
    """Tests for SidecarClient and SidecarSigner."""

    def setUp(self):
        self.signer = SidecarSigner(
            private_key_source="sidecar/keys/worker_ed25519.pem"
        )
        self.validator = JWTValidator(
            public_key=self.signer.private_key.public_key()
        )
        self.client = SidecarClient(
            base_url="http://127.0.0.1:8001",
            signer=self.signer,
        )

    def test_signer_generates_valid_jwt(self):
        run_id = str(uuid.uuid4())
        token = self.signer.generate_token(run_id=run_id)

        payload = self.validator.validate_token(token, expected_run_id=run_id)
        assert payload["sub"] == run_id
        assert payload["iss"] == "urn:django:control-plane:worker"
        assert payload["aud"] == "urn:sidecar:langgraph:reasoning"

    @patch("httpx.Client.post")
    def test_client_executes_run_successfully(self, mock_post):
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "status": "COMPLETED",
            "action_type": "CREATE_TASK",
            "proposal_payload": {"title": "Call customer"},
        }
        mock_post.return_value = mock_response

        run_id = str(uuid.uuid4())
        payload = {"context": {"lead_id": "123"}}
        result = self.client.execute_run(run_id, payload)

        assert result["status"] == "COMPLETED"
        assert result["action_type"] == "CREATE_TASK"

        # Verify call arguments
        mock_post.assert_called_once()
        args, kwargs = mock_post.call_args
        assert f"/v1/agent-runs/{run_id}" in args[0]
        assert "Authorization" in kwargs["headers"]
        assert kwargs["headers"]["Authorization"].startswith("Bearer ")
        assert kwargs["json"] == payload

    @override_settings(SIDECAR_ENABLED=False)
    def test_kill_switch_blocks_call_sub_10ms(self):
        run_id = str(uuid.uuid4())
        start = time.perf_counter()

        with pytest.raises(SidecarKillSwitchActiveError, match="SIDECAR_ENABLED=False"):
            self.client.execute_run(run_id, {"context": {}})

        duration_ms = (time.perf_counter() - start) * 1000
        assert duration_ms < 10.0, f"Kill switch took {duration_ms:.2f}ms (must be <10ms)"

    @patch("httpx.Client.post")
    def test_client_handles_timeout(self, mock_post):
        mock_post.side_effect = httpx.TimeoutException("Read timed out")
        run_id = str(uuid.uuid4())

        with pytest.raises(SidecarTimeoutError, match="timed out"):
            self.client.execute_run(run_id, {})

    @patch("httpx.Client.post")
    def test_client_handles_connection_error(self, mock_post):
        mock_post.side_effect = httpx.NetworkError("Connection refused")
        run_id = str(uuid.uuid4())

        with pytest.raises(SidecarConnectionError, match="Failed to connect"):
            self.client.execute_run(run_id, {})

    @patch("httpx.Client.post")
    def test_client_handles_http_error_response(self, mock_post):
        mock_response = MagicMock()
        mock_response.status_code = 401
        mock_response.text = "Unauthorized: Invalid signature"
        mock_post.return_value = mock_response

        run_id = str(uuid.uuid4())
        with pytest.raises(SidecarResponseError) as exc_info:
            self.client.execute_run(run_id, {})

        assert exc_info.value.status_code == 401
