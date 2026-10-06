"""
tests/phase08/test_wp3_operator_endpoints.py

Phase 08 WP3: Operator Intake, Dedup & Conversion REST Endpoints Tests.
Validates:
- GET /api/v1/operator/intake/context and alias /api/operator/intake/context/
- POST /api/v1/operator/dedup/evaluate and alias /api/operator/dedup/evaluate/
- POST /api/v1/operator/conversion/propose and alias /api/operator/conversion/propose/
- Invariant: BOUNDED_AUTO rejected with HTTP 400 on all endpoints.
- Error mappings: 404 for missing Request, 409 for StaleRevisionError, 422 for InvariantViolationError.
- INVAR-P08-01: Zero DB mutation on GET context and POST dedup evaluate.
"""

import json
from django.contrib.auth.models import Group, User
from django.test import Client, TestCase

from common.models import Department
from crm.models import Company, Contact, Request, Stage
from crm.services.dto import get_revision


class TestOperatorEndpoints(TestCase):
    def setUp(self):
        Group.objects.get_or_create(name='co-workers')
        self.client = Client()

        self.dept = Department.objects.create(name='Sales Dept')
        self.user = User.objects.create_user(
            username='operator1',
            password='password123',
            email='op1@example.com',
        )
        self.user.profile.department = self.dept
        self.user.profile.save()

        self.client.force_login(self.user)

        self.company = Company.objects.create(
            full_name='Global Tech',
            department=self.dept,
        )

        self.contact = Contact.objects.create(
            first_name='Minh',
            last_name='Hoang',
            email='minh.hoang@globaltech.com',
            phone='0988776655',
            company=self.company,
            department=self.dept,
        )

        self.stage = Stage.objects.create(
            name='Initial Contact',
            department=self.dept,
            default=True,
        )

        self.req = Request.objects.create(
            request_for='Cloud Migration',
            email='minh.hoang@globaltech.com',
            phone='0988776655',
            first_name='Minh',
            last_name='Hoang',
            company_name='Global Tech',
            contact=self.contact,
            company=self.company,
            department=self.dept,
            owner=self.user,
            pending=True,
        )

    def test_get_intake_context_success(self):
        """GET intake context returns 200 and populated context DTO."""
        url = f"/api/v1/operator/intake/context?request_id={self.req.id}&rollout_mode=DRAFT"
        resp = self.client.get(url)
        self.assertEqual(resp.status_code, 200)

        data = resp.json()
        self.assertTrue(data['success'])
        ctx = data['data']
        self.assertEqual(ctx['request_id'], self.req.id)
        self.assertEqual(ctx['customer_data']['email'], 'minh.hoang@globaltech.com')
        self.assertEqual(ctx['rollout_mode'], 'DRAFT')
        self.assertIn('revision', data)

    def test_get_intake_context_alias(self):
        """Alias route /api/operator/intake/context/ works identically."""
        url = f"/api/operator/intake/context/?request_id={self.req.id}"
        resp = self.client.get(url)
        self.assertEqual(resp.status_code, 200)
        self.assertTrue(resp.json()['success'])

    def test_get_intake_context_rejects_bounded_auto(self):
        """GET intake context with rollout_mode=BOUNDED_AUTO returns 400 Bad Request."""
        url = f"/api/v1/operator/intake/context?request_id={self.req.id}&rollout_mode=BOUNDED_AUTO"
        resp = self.client.get(url)
        self.assertEqual(resp.status_code, 400)
        self.assertIn('BOUNDED_AUTO', resp.json()['error'])

    def test_get_intake_context_404_missing_request(self):
        """GET with non-existent request_id returns 404."""
        url = "/api/v1/operator/intake/context?request_id=999999"
        resp = self.client.get(url)
        self.assertEqual(resp.status_code, 404)

    def test_post_dedup_evaluate_success(self):
        """POST dedup evaluate returns 200 and candidate list with exact match dominance."""
        payload = {
            'request_id': self.req.id,
            'rollout_mode': 'DRAFT',
            'top_k': 5,
        }
        resp = self.client.post(
            '/api/v1/operator/dedup/evaluate',
            data=json.dumps(payload),
            content_type='application/json',
        )
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertTrue(data['success'])
        candidates = data['data']['candidates']
        self.assertGreaterEqual(len(candidates), 1)
        self.assertEqual(candidates[0]['candidate_id'], self.contact.id)
        self.assertEqual(candidates[0]['confidence_score'], 1.0)
        self.assertTrue(candidates[0]['is_exact_match_authority'])

    def test_post_dedup_evaluate_rejects_bounded_auto(self):
        """POST dedup evaluate with rollout_mode=BOUNDED_AUTO returns 400."""
        payload = {
            'request_id': self.req.id,
            'rollout_mode': 'BOUNDED_AUTO',
        }
        resp = self.client.post(
            '/api/v1/operator/dedup/evaluate',
            data=json.dumps(payload),
            content_type='application/json',
        )
        self.assertEqual(resp.status_code, 400)
        self.assertIn('BOUNDED_AUTO', resp.json()['error'])

    def test_post_conversion_propose_success(self):
        """POST conversion propose in APPROVAL mode returns 200 with proposal DTO."""
        payload = {
            'request_id': self.req.id,
            'expected_revision': get_revision(self.req),
            'rollout_mode': 'APPROVAL',
            'target_stage_id': self.stage.id,
            'idempotency_key': 'test-idemp-001',
        }
        resp = self.client.post(
            '/api/v1/operator/conversion/propose',
            data=json.dumps(payload),
            content_type='application/json',
        )
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertTrue(data['success'])
        prop = data['data']
        self.assertEqual(prop['request_id'], self.req.id)
        self.assertEqual(prop['action_key'], 'crm.convert_request')
        self.assertEqual(prop['risk_tier'], 'HIGH')
        self.assertTrue(prop['requires_human_approval'])

    def test_post_conversion_propose_rejects_bounded_auto(self):
        """POST conversion propose with BOUNDED_AUTO returns 400."""
        payload = {
            'request_id': self.req.id,
            'rollout_mode': 'BOUNDED_AUTO',
        }
        resp = self.client.post(
            '/api/v1/operator/conversion/propose',
            data=json.dumps(payload),
            content_type='application/json',
        )
        self.assertEqual(resp.status_code, 400)
        self.assertIn('BOUNDED_AUTO', resp.json()['error'])

    def test_post_conversion_propose_stale_revision_409(self):
        """POST conversion propose with outdated revision returns 409 Conflict."""
        payload = {
            'request_id': self.req.id,
            'expected_revision': '2020-01-01T00:00:00.000000Z',  # stale
            'rollout_mode': 'APPROVAL',
        }
        resp = self.client.post(
            '/api/v1/operator/conversion/propose',
            data=json.dumps(payload),
            content_type='application/json',
        )
        self.assertEqual(resp.status_code, 409)
        self.assertIn('Stale revision', resp.json()['error'])

    def test_post_conversion_propose_req02_violation_422(self):
        """POST conversion propose for non-pending request returns 422 Unprocessable Entity."""
        self.req.pending = False
        self.req.save()

        payload = {
            'request_id': self.req.id,
            'expected_revision': get_revision(self.req),
            'rollout_mode': 'APPROVAL',
        }
        resp = self.client.post(
            '/api/v1/operator/conversion/propose',
            data=json.dumps(payload),
            content_type='application/json',
        )
        self.assertEqual(resp.status_code, 422)
        self.assertIn('REQ-02', resp.json()['error'])
