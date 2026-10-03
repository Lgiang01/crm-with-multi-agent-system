"""
Schema and Model Tests for Phase 05 Governance Cockpit (WP1).
Validates new fields, composite indexes, and integrity constraints on ActionProposal and AgentRun.
"""

import hashlib
import uuid
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.db import IntegrityError, connection
from django.db.models import ProtectedError
from django.test import TestCase
from django.utils import timezone

from agent_runtime.models import (
    ActionProposal,
    AgentRelease,
    AgentRun,
    ProposalStatus,
    RiskTier,
    RunStatus,
)
from common.models import Department

User = get_user_model()


class Phase05SchemaTestCase(TestCase):
    """Test suite verifying Phase 05 database schema additions and indexes."""

    def setUp(self):
        Group.objects.get_or_create(name='co-workers')
        self.dept = Department.objects.create(name="Schema Test Dept")
        self.actor = User.objects.create_user(
            username="schema_actor",
            password="password123",
            email="actor@example.com"
        )
        self.approver = User.objects.create_user(
            username="schema_approver",
            password="password123",
            email="approver@example.com"
        )
        self.claimer = User.objects.create_user(
            username="schema_claimer",
            password="password123",
            email="claimer@example.com"
        )
        self.rejecter = User.objects.create_user(
            username="schema_rejecter",
            password="password123",
            email="rejecter@example.com"
        )

        self.release = AgentRelease.objects.create(
            name="Schema Test Release",
            version="1.0.0",
            is_active=True
        )

        self.run = AgentRun.objects.create(
            actor=self.actor,
            department=self.dept,
            release=self.release,
            idempotency_key_hash=hashlib.sha256(b"schema-test-key").hexdigest(),
            context_hash=hashlib.sha256(b"context").hexdigest(),
            status=RunStatus.PROPOSED,
        )

    def test_action_proposal_new_fields_and_defaults(self):
        """ActionProposal supports claimed_by, claimed_at, rejected_by, revision, reconciliation_note."""
        proposal = ActionProposal.objects.create(
            run=self.run,
            tool_call_id="call-001",
            action_key="crm.create_lead",
            risk_tier=RiskTier.LOW,
            sanitized_input={"name": "Test Lead"},
            status=ProposalStatus.PROPOSED,
        )

        # Check default values
        self.assertIsNone(proposal.claimed_by)
        self.assertIsNone(proposal.claimed_at)
        self.assertIsNone(proposal.rejected_by)
        self.assertEqual(proposal.revision, 1)
        self.assertEqual(proposal.rejection_reason, "")
        self.assertEqual(proposal.reconciliation_note, "")

        # Update new fields
        now = timezone.now()
        proposal.claimed_by = self.claimer
        proposal.claimed_at = now
        proposal.rejected_by = self.rejecter
        proposal.revision = 2
        proposal.rejection_reason = "Out of policy"
        proposal.reconciliation_note = "Resolved via audit ticket #1024"
        proposal.save()

        proposal.refresh_from_db()
        self.assertEqual(proposal.claimed_by, self.claimer)
        self.assertIsNotNone(proposal.claimed_at)
        self.assertEqual(proposal.rejected_by, self.rejecter)
        self.assertEqual(proposal.revision, 2)
        self.assertEqual(proposal.rejection_reason, "Out of policy")
        self.assertEqual(proposal.reconciliation_note, "Resolved via audit ticket #1024")

    def test_reverse_relations_on_user(self):
        """Verify claimed_proposals and rejected_proposals reverse accessors on User."""
        proposal = ActionProposal.objects.create(
            run=self.run,
            tool_call_id="call-002",
            action_key="crm.update_deal",
            risk_tier=RiskTier.MEDIUM,
            sanitized_input={"amount": 1000},
            status=ProposalStatus.PROPOSED,
            claimed_by=self.claimer,
            claimed_at=timezone.now(),
            rejected_by=self.rejecter,
        )

        self.assertIn(proposal, self.claimer.claimed_proposals.all())
        self.assertIn(proposal, self.rejecter.rejected_proposals.all())

    def test_protect_on_delete_claimed_by_and_rejected_by(self):
        """Deleting a User referenced by claimed_by or rejected_by raises ProtectedError."""
        ActionProposal.objects.create(
            run=self.run,
            tool_call_id="call-003",
            action_key="crm.delete_lead",
            risk_tier=RiskTier.HIGH,
            status=ProposalStatus.PROPOSED,
            claimed_by=self.claimer,
            claimed_at=timezone.now(),
        )

        with self.assertRaises(ProtectedError):
            self.claimer.delete()

        proposal2 = ActionProposal.objects.create(
            run=self.run,
            tool_call_id="call-004",
            action_key="crm.archive_deal",
            risk_tier=RiskTier.HIGH,
            status=ProposalStatus.REJECTED,
            rejected_by=self.rejecter,
            rejection_reason="Unauthorized",
        )

        with self.assertRaises(ProtectedError):
            self.rejecter.delete()

    def test_composite_indexes_registered_on_models(self):
        """Verify composite indexes exist in model metadata."""
        # ActionProposal indexes
        ap_indexes = ActionProposal._meta.indexes
        ap_index_fields = [idx.fields for idx in ap_indexes]
        self.assertIn(['status', 'created_at'], ap_index_fields)
        self.assertIn(['status', 'risk_tier', 'created_at'], ap_index_fields)

        # AgentRun indexes
        ar_indexes = AgentRun._meta.indexes
        ar_index_fields = [idx.fields for idx in ar_indexes]
        self.assertIn(['status', 'department', 'created_at'], ar_index_fields)

    def test_composite_indexes_filtering_queries(self):
        """Verify queries utilizing composite indexes execute without SQL errors."""
        # Filter on status and created_at
        qs1 = ActionProposal.objects.filter(
            status=ProposalStatus.PROPOSED,
            created_at__lte=timezone.now()
        ).order_by('-created_at')
        list(qs1)

        # Filter on status, risk_tier, and created_at
        qs2 = ActionProposal.objects.filter(
            status=ProposalStatus.PROPOSED,
            risk_tier=RiskTier.HIGH,
            created_at__lte=timezone.now()
        ).order_by('-created_at')
        list(qs2)

        # Filter on status, department, and created_at on AgentRun
        qs3 = AgentRun.objects.filter(
            status=RunStatus.PROPOSED,
            department=self.dept,
            created_at__lte=timezone.now()
        ).order_by('-created_at')
        list(qs3)
