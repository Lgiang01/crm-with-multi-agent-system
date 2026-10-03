"""
Phase 04 Baseline Snapshot: Control Plane APIs and Ingress Contracts.
INVAR-P04-01: Baseline verification of Phase 03 API contracts.
"""

import hashlib
import json
import uuid
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.test import Client, TestCase, override_settings
from django.urls import reverse

from agent_runtime.models import (
    AgentRelease,
    AgentRun,
    RunStatus,
)
from common.models import Department

User = get_user_model()


class ApiBaselineTestCase(TestCase):
    """Snapshot tests verifying Phase 03 Ingress & Internal APIs."""

    def setUp(self):
        self.client = Client()

        Group.objects.get_or_create(name='co-workers')
        self.operators_group, _ = Group.objects.get_or_create(name='operators')
        self.dept = Department.objects.create(name='API Dept')

        self.actor = User.objects.create_user(
            username='api_user',
            password='testpassword123',
            email='api@example.com'
        )
        self.actor.groups.add(self.operators_group, self.dept)

        self.release = AgentRelease.objects.create(
            name='API Agent',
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

    def test_get_agent_run_contract(self):
        self.client.force_login(self.actor)
        response = self.client.get(
            reverse('agent_runtime:agent_run_detail', kwargs={'run_id': self.run.id})
        )
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertTrue(data['success'])
        self.assertEqual(data['data']['run_id'], str(self.run.id))
        self.assertEqual(data['data']['status'], RunStatus.RECEIVED)

    @override_settings(CONTROL_PLANE_ENABLED=False)
    def test_kill_switch_blocks_ingress(self):
        self.client.force_login(self.actor)
        response = self.client.post(
            reverse('agent_runtime:agent_run_create'),
            data=json.dumps({"intent": "test"}),
            content_type='application/json',
            HTTP_IDEMPOTENCY_KEY=f"key-{uuid.uuid4()}",
        )
        self.assertEqual(response.status_code, 503)
        data = response.json()
        self.assertFalse(data['success'])
        self.assertEqual(data['error']['code'], 'SERVICE_UNAVAILABLE')
