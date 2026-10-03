"""
Unit tests for SidecarClient.resume_run helper and DTO integration (WP4).
Verifies fresh JTI generation, Ed25519 signing, fail-closed payload validation,
kill-switch enforcement (<10ms), and error handling.
"""

import time
import uuid
from unittest.mock import MagicMock, patch
import pytest
import httpx
from django.test import SimpleTestCase, override_settings

from agent_runtime.dto.sidecar_dtos import (
    AgentRunResponseDTO,
    AgentRunResumeRequestDTO,
    ExecutionState,
)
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


class SidecarResumeClientTestCase(SimpleTestCase):
    """Tests for SidecarClient.resume_run and HITL resume integration."""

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

    @patch("httpx.Client.post")
    def test_resume_run_approved_success(self, mock_post):
        run_id = uuid.uuid4()
        proposal_id = uuid.uuid4()

        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "run_id": str(run_id),
            "execution_state": "COMPLETED",
            "output_text": "Proposal approved and converted successfully.",
            "proposals": [
                {
                    "proposal_id": str(proposal_id),
                    "action_key": "crm.convert_request",
                    "sanitized_payload": {"deal_id": 502},
                    "evidence_ids": [],
                    "estimated_risk": "HIGH",
                }
            ],
            "steps": [
                {
                    "step_index": 4,
                    "node_name": "handle_resume",
                    "tokens_consumed": 0,
                    "duration_ms": 1.5,
                }
            ],
            "total_tokens_used": 120,
            "error_message": None,
        }
        mock_post.return_value = mock_response

        payload = {
            "run_id": str(run_id),
            "proposal_id": str(proposal_id),
            "tool_call_id": "call-001",
            "decision": "APPROVED",
            "result_payload": {"deal_id": 502},
        }

        result = self.client.resume_run(run_id, payload)

        assert isinstance(result, AgentRunResponseDTO)
        assert result.run_id == run_id
        assert result.execution_state == ExecutionState.COMPLETED
        assert "converted successfully" in result.output_text

        # Verify POST arguments
        mock_post.assert_called_once()
        args, kwargs = mock_post.call_args
        assert f"/v1/agent-runs/{run_id}/resume" in args[0]
        assert "Authorization" in kwargs["headers"]
        assert kwargs["headers"]["Authorization"].startswith("Bearer ")

    @patch("httpx.Client.post")
    def test_resume_run_rejected_success(self, mock_post):
        run_id = uuid.uuid4()
        proposal_id = uuid.uuid4()

        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "run_id": str(run_id),
            "execution_state": "CANCELLED",
            "output_text": "Rejected by compliance officer",
            "proposals": [],
            "steps": [],
            "total_tokens_used": 90,
            "error_message": None,
        }
        mock_post.return_value = mock_response

        dto = AgentRunResumeRequestDTO(
            run_id=run_id,
            proposal_id=proposal_id,
            tool_call_id="call-002",
            decision="REJECTED",
            rejection_reason="Rejected by compliance officer",
        )

        result = self.client.resume_run(run_id, dto)

        assert isinstance(result, AgentRunResponseDTO)
        assert result.execution_state == ExecutionState.CANCELLED
        assert result.output_text == "Rejected by compliance officer"

    @patch("httpx.Client.post")
    def test_fresh_jti_generated_on_each_call(self, mock_post):
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "run_id": str(uuid.uuid4()),
            "execution_state": "COMPLETED",
            "output_text": "OK",
            "proposals": [],
            "steps": [],
            "total_tokens_used": 0,
            "error_message": None,
        }
        mock_post.return_value = mock_response

        run_id = uuid.uuid4()
        proposal_id = uuid.uuid4()
        payload = {
            "run_id": str(run_id),
            "proposal_id": str(proposal_id),
            "tool_call_id": "call-1",
            "decision": "APPROVED",
        }

        # First call
        self.client.resume_run(run_id, payload)
        auth_hdr_1 = mock_post.call_args[1]["headers"]["Authorization"]
        token_1 = auth_hdr_1.split()[1]

        # Second call
        self.client.resume_run(run_id, payload)
        auth_hdr_2 = mock_post.call_args[1]["headers"]["Authorization"]
        token_2 = auth_hdr_2.split()[1]

        # Verify tokens have different JTIs
        payload_1 = self.validator.validate_token(token_1, expected_run_id=str(run_id))
        payload_2 = self.validator.validate_token(token_2, expected_run_id=str(run_id))
        assert payload_1["jti"] != payload_2["jti"]

    @override_settings(SIDECAR_ENABLED=False)
    def test_kill_switch_blocks_resume_sub_10ms(self):
        run_id = uuid.uuid4()
        start = time.perf_counter()

        with pytest.raises(SidecarKillSwitchActiveError, match="SIDECAR_ENABLED=False"):
            self.client.resume_run(run_id, {
                "run_id": str(run_id),
                "proposal_id": str(uuid.uuid4()),
                "tool_call_id": "c1",
                "decision": "APPROVED",
            })

        duration_ms = (time.perf_counter() - start) * 1000
        assert duration_ms < 10.0, f"Kill switch took {duration_ms:.2f}ms (must be <10ms)"

    @patch("httpx.Client.post")
    def test_resume_handles_timeout(self, mock_post):
        mock_post.side_effect = httpx.TimeoutException("Resume timed out")
        run_id = uuid.uuid4()

        with pytest.raises(SidecarTimeoutError, match="timed out"):
            self.client.resume_run(run_id, {
                "run_id": str(run_id),
                "proposal_id": str(uuid.uuid4()),
                "tool_call_id": "c1",
                "decision": "APPROVED",
            })

    @patch("httpx.Client.post")
    def test_resume_handles_connection_error(self, mock_post):
        mock_post.side_effect = httpx.NetworkError("Sidecar host unreachable")
        run_id = uuid.uuid4()

        with pytest.raises(SidecarConnectionError, match="Failed to connect"):
            self.client.resume_run(run_id, {
                "run_id": str(run_id),
                "proposal_id": str(uuid.uuid4()),
                "tool_call_id": "c1",
                "decision": "APPROVED",
            })

    @patch("httpx.Client.post")
    def test_resume_handles_http_error_response(self, mock_post):
        mock_response = MagicMock()
        mock_response.status_code = 404
        mock_response.text = "Agent run not found in checkpointer"
        mock_post.return_value = mock_response

        run_id = uuid.uuid4()
        with pytest.raises(SidecarResponseError) as exc_info:
            self.client.resume_run(run_id, {
                "run_id": str(run_id),
                "proposal_id": str(uuid.uuid4()),
                "tool_call_id": "c1",
                "decision": "APPROVED",
            })

        assert exc_info.value.status_code == 404

    def test_resume_fail_closed_invalid_payload(self):
        run_id = uuid.uuid4()
        # Invalid payload: missing proposal_id and invalid decision
        with pytest.raises(SidecarClientError, match="Invalid resume request payload"):
            self.client.resume_run(run_id, {
                "run_id": str(run_id),
                "decision": "UNKNOWN_DECISION",
            })
