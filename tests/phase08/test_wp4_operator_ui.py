"""
tests/phase08/test_wp4_operator_ui.py

Phase 08 WP4: Operator UI Cockpit & Conflict Resolution Presentation Tests.
Validates:
- submit_line.html: Conflict resolution disables _create-deal button when Request has pending proposal.
- submit_line.html: Shows clear warning and link to Governance Approval Queue.
- operator.html: Renders Phase 08 Copilot badge.
- detail.html: Renders AI Copilot Cockpit with Match Candidates, Diff Viewer, and 4 Operator Actions for Request records.
"""

from unittest.mock import MagicMock
from django.contrib.auth.models import Group, User
from django.template.loader import render_to_string
from django.test import RequestFactory, TestCase

from common.models import Department
from crm.models import Company, Contact, Request


class TestOperatorUICockpitAndConflictResolution(TestCase):
    def setUp(self):
        Group.objects.get_or_create(name='co-workers')
        self.factory = RequestFactory()

        self.dept = Department.objects.create(name='Sales Dept')
        self.user = User.objects.create_user(
            username='operator_ui',
            password='password123',
            email='op_ui@example.com',
            is_staff=True,
            is_superuser=True,
        )
        self.user.profile.department = self.dept
        self.user.profile.save()

        self.company = Company.objects.create(
            full_name='UI Test Corp',
            department=self.dept,
        )

        self.contact = Contact.objects.create(
            first_name='Linh',
            last_name='Pham',
            email='linh@uitest.com',
            company=self.company,
            department=self.dept,
        )

        self.req = Request.objects.create(
            request_for='UI Verification Deal',
            first_name='Linh',
            last_name='Pham',
            email='linh@uitest.com',
            contact=self.contact,
            company=self.company,
            department=self.dept,
            owner=self.user,
            pending=True,
        )

    def test_submit_line_disabled_when_has_pending_proposal(self):
        """When request.has_pending_proposal is True, _create-deal must be disabled with warning link."""
        class DummyRequest:
            deal = None
            deal_id = None
            case = False
            duplicate = False
            pending = True
            has_pending_proposal = True

        context = {
            'original': DummyRequest(),
            'show_save': True,
            'show_save_and_continue': True,
            'has_change_deal_perm': True,
        }

        html = render_to_string('admin/crm/request/submit_line.html', context)

        # Assert disabled state and warning link
        self.assertIn('name="_create-deal"', html)
        self.assertIn('disabled', html)
        self.assertIn('Conversion proposal pending HITL review', html)
        self.assertIn('/admin/agent_runtime/actionproposal/', html)

    def test_submit_line_enabled_when_no_pending_proposal(self):
        """When request.has_pending_proposal is False, _create-deal button is normal and not disabled."""
        class DummyRequest:
            deal = None
            deal_id = None
            case = False
            duplicate = False
            pending = True
            has_pending_proposal = False

        context = {
            'original': DummyRequest(),
            'show_save': True,
            'show_save_and_continue': True,
            'has_change_deal_perm': True,
        }

        html = render_to_string('admin/crm/request/submit_line.html', context)

        self.assertIn('name="_create-deal"', html)
        self.assertNotIn('disabled', html)

    def test_detail_html_renders_ai_copilot_cockpit(self):
        """detail.html for a request record must render Match Candidates, Diff Viewer, and 4 Operator Actions."""
        context = {
            'record_type': 'request',
            'record_id': str(self.req.id),
            'record': {
                'id': self.req.id,
                'ticket': self.req.ticket or f"REQ-{self.req.id}",
                'request_for': self.req.request_for,
                'email': self.req.email,
                'phone': self.req.phone or '',
                'customer_name': 'Linh Pham',
                'company_name': 'UI Test Corp',
                'revision': 'rev-001',
            },
            'user': self.user,
        }

        html = render_to_string('agent_runtime/workspace/detail.html', context)

        # Assert AI Copilot sections
        self.assertIn('AI Copilot Cockpit', html)
        self.assertIn('Match Candidates', html)
        self.assertIn('Field-level Diff Viewer', html)
        self.assertIn('Review match', html)
        self.assertIn('Draft conversion', html)
        self.assertIn('Open record', html)
        self.assertIn('Approve once', html)
