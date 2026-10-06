"""
tests/phase06/test_wp0_namespace_fixes.py

Unit and regression tests verifying FINDING-04 (URL namespace alignment to site:)
and FINDING-05 (removal of hardcoded mock strings and prototype drawer/modal includes).
"""
import re
from pathlib import Path
from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.test import Client, TestCase
from django.urls import reverse

from common.models import Department
from crm.models import Company, Contact, Deal, Lead, Request, Stage
from tasks.models import Task, TaskStage

User = get_user_model()


class TestWP0NamespaceAndHygieneFixes(TestCase):
    """
    Test suite for WP0 Red-Team bug fixes:
    FINDING-04: URL namespace alignment to 'site:' for Lead, Contact, Company, and Dashboards
    FINDING-05: Eradication of fake hardcoded strings (TechCorp, FPT Telecom) and removal of mock includes
    """

    def setUp(self):
        Group.objects.get_or_create(name='co-workers')
        self.dept = Department.objects.create(name="Namespace Test Dept")
        self.user = User.objects.create_superuser(
            username="wp0_ns_admin", password="password123", email="admin@ns.local"
        )
        self.client = Client()
        self.client.login(username=self.user.username, password="password123")

        self.stage = Stage.objects.create(name="Stage NS", department=self.dept, index_number=1)
        self.task_stage = TaskStage.objects.create(name="Stage Task NS", active=True, index_number=1)

    def test_lead_get_absolute_url_uses_site_namespace(self):
        """FINDING-04: Lead.get_absolute_url() returns URL under 'site:crm_lead_change'."""
        lead = Lead.objects.create(
            first_name="John",
            last_name="Doe",
            owner=self.user,
            department=self.dept,
        )
        expected_url = reverse('site:crm_lead_change', args=(lead.id,))
        self.assertEqual(lead.get_absolute_url(), expected_url)
        self.assertIn('/crm/lead/', lead.get_absolute_url())

    def test_contact_get_absolute_url_uses_site_namespace(self):
        """FINDING-04: Contact.get_absolute_url() returns URL under 'site:crm_contact_change'."""
        company = Company.objects.create(full_name="Acme Corp NS", owner=self.user)
        contact = Contact.objects.create(
            first_name="Jane",
            last_name="Smith",
            company=company,
            owner=self.user,
            department=self.dept,
        )
        expected_url = reverse('site:crm_contact_change', args=(contact.id,))
        self.assertEqual(contact.get_absolute_url(), expected_url)
        self.assertIn('/crm/contact/', contact.get_absolute_url())

    def test_company_get_absolute_url_uses_site_namespace(self):
        """FINDING-04: Company.get_absolute_url() returns URL under 'site:crm_company_change'."""
        company = Company.objects.create(full_name="Global Tech NS", owner=self.user)
        expected_url = reverse('site:crm_company_change', args=(company.id,))
        self.assertEqual(company.get_absolute_url(), expected_url)
        self.assertIn('/crm/company/', company.get_absolute_url())

    def test_sales_dashboard_template_uses_site_crm_deal_change(self):
        """FINDING-04: Sales dashboard template links use 'site:crm_deal_change', not 'admin:'."""
        template_path = Path(settings.BASE_DIR) / "templates" / "admin" / "dashboards" / "sales_dashboard.html"
        content = template_path.read_text(encoding="utf-8")

        self.assertIn("site:crm_deal_change", content)
        self.assertNotIn("admin:crm_deal_change", content)

    def test_operator_dashboard_template_uses_site_crm_request_change(self):
        """FINDING-04: Operator dashboard template links use 'site:crm_request_change', not 'admin:'."""
        template_path = Path(settings.BASE_DIR) / "templates" / "admin" / "dashboards" / "operator_dashboard.html"
        content = template_path.read_text(encoding="utf-8")

        self.assertIn("site:crm_request_change", content)
        self.assertNotIn("admin:crm_request_change", content)

    def test_task_dashboard_template_uses_site_tasks_task_change(self):
        """FINDING-04: Task dashboard template links use 'site:tasks_task_change', not 'admin:'."""
        template_path = Path(settings.BASE_DIR) / "templates" / "admin" / "dashboards" / "task_dashboard.html"
        content = template_path.read_text(encoding="utf-8")

        self.assertIn("site:tasks_task_change", content)
        self.assertNotIn("admin:tasks_task_change", content)

    def test_dashboard_templates_have_zero_admin_crm_or_tasks_links(self):
        """FINDING-04: Entire templates/admin/dashboards/ directory has ZERO 'admin:crm_' or 'admin:tasks_' links."""
        dashboards_dir = Path(settings.BASE_DIR) / "templates" / "admin" / "dashboards"
        pattern = re.compile(r"admin:(crm|tasks)_")

        for html_file in dashboards_dir.glob("*.html"):
            content = html_file.read_text(encoding="utf-8")
            match = pattern.search(content)
            self.assertIsNone(
                match,
                f"Found forbidden namespace in {html_file.name}: {match.group(0) if match else ''}"
            )

    def test_change_form_no_hardcoded_fake_includes(self):
        """
        FINDING-05: crm/templates/admin/crm/change_form.html does NOT include
        ai_copilot_drawer.html or ai_proposals_modal.html with fake mock strings.
        """
        change_form_path = Path(settings.BASE_DIR) / "crm" / "templates" / "admin" / "crm" / "change_form.html"
        content = change_form_path.read_text(encoding="utf-8")

        self.assertNotIn('{% include "admin/includes/ai_copilot_drawer.html" %}', content)
        self.assertNotIn('{% include "admin/includes/ai_proposals_modal.html" %}', content)
        self.assertNotIn('axiom-open-copilot-trigger-btn', content)

    def test_zero_occurrences_of_fake_strings_in_repository(self):
        """
        FINDING-05: Scan templates and static files to verify 0 occurrences of 'TechCorp' and 'FPT Telecom'.
        """
        base_dir = Path(settings.BASE_DIR)
        scan_dirs = [
            base_dir / "templates",
            base_dir / "crm" / "templates",
            base_dir / "common" / "static",
        ]

        fake_patterns = ["TechCorp", "FPT Telecom"]
        for sdir in scan_dirs:
            if not sdir.exists():
                continue
            for file_path in sdir.rglob("*"):
                if file_path.is_file() and file_path.suffix in (".html", ".js", ".py"):
                    content = file_path.read_text(encoding="utf-8", errors="ignore")
                    for fake in fake_patterns:
                        self.assertNotIn(
                            fake,
                            content,
                            f"Forbidden fake string '{fake}' found in {file_path.relative_to(base_dir)}"
                        )
