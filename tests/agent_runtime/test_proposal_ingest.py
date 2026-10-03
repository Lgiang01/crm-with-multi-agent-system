"""
Unit and Integration tests for ProposalIngestService and Cockpit Sidecar Health (WP7).
"""

import hashlib
import uuid
from unittest.mock import MagicMock, patch
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.test import Client, TestCase, override_settings
from django.urls import reverse

from agent_runtime.dto.sidecar_dtos import (
    ActionProposalDTO,
    AgentRunResponseDTO,
    ExecutionState,
    StepExecutionDTO,
)
from agent_runtime.models import (
    ActionProposal,
    AgentRelease,
    AgentRun,
    OutboxEvent,
    PolicyDecision,
    PolicyVerdict,
    ProposalStatus,
    RiskTier,
    RunStatus,
)
from agent_runtime.services import (
    AgentRunNotFoundError,
    ProposalIngestService,
)
from common.models import Department

User = get_user_model()


class ProposalIngestTestCase(TestCase):
    """Test suite for ProposalIngestService and Admin Cockpit Health."""

    def setUp(self):
        Group.objects.get_or_create(name='co-workers')
        self.operators_group, _ = Group.objects.get_or_create(name='operators')
        self.managers_group, _ = Group.objects.get_or_create(name='managers')
        self.dept = Department.objects.create(name='Ingest Dept')

        self.actor = User.objects.create_user(
            username='ingest_user',
            password='testpassword123',
            email='ingest@example.com'
        )
        self.actor.groups.add(self.operators_group, self.dept)

        self.manager = User.objects.create_user(
            username='ingest_manager',
            password='testpassword123',
            email='manager@example.com'
        )
        self.manager.groups.add(self.managers_group, self.dept)

        self.release = AgentRelease.objects.create(
            name='Ingest Release',
            version='v1.0.0',
            is_active=True,
        )

        raw_key = f"key-{uuid.uuid4()}"
        self.run = AgentRun.objects.create(
            actor=self.actor,
            department=self.dept,
            idempotency_key_hash=hashlib.sha256(raw_key.encode()).hexdigest(),
            status=RunStatus.RECEIVED,
            release=self.release,
        )

    def test_ingest_response_success(self):
        prop_id = uuid.uuid4()
        response_dto = AgentRunResponseDTO(
            run_id=self.run.id,
            execution_state=ExecutionState.COMPLETED,
            output_text="Action planned successfully.",
            proposals=[
                ActionProposalDTO(
                    proposal_id=prop_id,
                    action_key="tasks.create_task",
                    sanitized_payload={"title": "Follow up"},
                    evidence_ids=["doc-1"],
                    estimated_risk="LOW",
                )
            ],
            steps=[
                StepExecutionDTO(
                    step_index=0,
                    node_name="route",
                    tokens_consumed=50,
                    duration_ms=10.0,
                )
            ],
            total_tokens_used=50,
        )

        result = ProposalIngestService.ingest_response(self.run.id, response_dto)

        assert result["status"] == RunStatus.PROPOSED
        assert result["proposals_ingested"] == 1

        # Verify DB records
        self.run.refresh_from_db()
        assert self.run.status == RunStatus.PROPOSED
        assert self.run.tokens_used == 50

        proposal = ActionProposal.objects.get(id=prop_id)
        assert proposal.action_key == "tasks.create_task"
        assert proposal.risk_tier == RiskTier.LOW
        assert proposal.run_id == self.run.id

        # Verify policy decision was evaluated and persisted
        decision = PolicyDecision.objects.filter(proposal=proposal).first()
        assert decision is not None

        # Verify OutboxEvent
        outbox = OutboxEvent.objects.filter(business_key=f"run-{self.run.id}").first()
        assert outbox is not None
        assert outbox.event_type == "agent_run.proposals_ingested"

    def test_ingest_response_waiting_human_status(self):
        response_dto = AgentRunResponseDTO(
            run_id=self.run.id,
            execution_state=ExecutionState.WAITING_HUMAN,
            output_text="Action requires approval.",
            proposals=[],
            steps=[],
            total_tokens_used=20,
        )
        ProposalIngestService.ingest_response(self.run.id, response_dto)

        self.run.refresh_from_db()
        assert self.run.status == RunStatus.WAITING_HUMAN

    def test_ingest_response_failed_status(self):
        response_dto = AgentRunResponseDTO(
            run_id=self.run.id,
            execution_state=ExecutionState.FAILED,
            output_text="",
            proposals=[],
            steps=[],
            total_tokens_used=10,
            error_message="Recursion limit exceeded",
        )
        ProposalIngestService.ingest_response(self.run.id, response_dto)

        self.run.refresh_from_db()
        assert self.run.status == RunStatus.NEEDS_ATTENTION
        assert self.run.error_message == "Recursion limit exceeded"

    def test_ingest_response_nonexistent_run_raises(self):
        fake_id = uuid.uuid4()
        response_dto = AgentRunResponseDTO(
            run_id=fake_id,
            execution_state=ExecutionState.COMPLETED,
            output_text="",
            total_tokens_used=0,
        )
        with self.assertRaises(AgentRunNotFoundError):
            ProposalIngestService.ingest_response(fake_id, response_dto)

    def test_cockpit_sidecar_health_requires_auth(self):
        client = Client()
        url = reverse('agent_runtime:cockpit_sidecar_health')
        resp = client.get(url)
        assert resp.status_code == 401

    def test_cockpit_sidecar_health_forbidden_for_operator(self):
        client = Client()
        client.force_login(self.actor)
        url = reverse('agent_runtime:cockpit_sidecar_health')
        resp = client.get(url)
        assert resp.status_code == 403

    @patch("httpx.Client.get")
    def test_cockpit_sidecar_health_success_for_manager(self, mock_get):
        client = Client()
        client.force_login(self.manager)

        mock_health = MagicMock()
        mock_health.status_code = 200
        mock_health.json.return_value = {"status": "healthy"}

        mock_ready = MagicMock()
        mock_ready.status_code = 200
        mock_ready.json.return_value = {"status": "ready", "model": "gemini-3.6-flash"}

        mock_get.side_effect = [mock_health, mock_ready]

        url = reverse('agent_runtime:cockpit_sidecar_health')
        resp = client.get(url)

        assert resp.status_code == 200
        data = resp.json()
        assert data["success"] is True
        assert data["data"]["reachable"] is True
        assert data["data"]["healthz"]["status"] == "healthy"

    @override_settings(SIDECAR_ENABLED=False)
    def test_cockpit_sidecar_health_reflects_kill_switch(self):
        client = Client()
        client.force_login(self.manager)
        url = reverse('agent_runtime:cockpit_sidecar_health')
        resp = client.get(url)

        assert resp.status_code == 200
        data = resp.json()
        assert data["data"]["sidecar_enabled"] is False
        assert data["data"]["kill_switch_active"] is True
