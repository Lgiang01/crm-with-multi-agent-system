from django.test import TestCase
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from common.models import Department
from crm.models import Company, Contact, Lead, Request

User = get_user_model()


class RequestStateBaselineTestCase(TestCase):
    """
    Captures baseline behavior of Request.find_contact_or_lead() (Phase 02/07 baseline).
    Verifies exact matching logic on email, phone, and company association.
    """

    def setUp(self):
        Group.objects.get_or_create(name="co-workers")
        self.dept = Department.objects.create(name="Commercial Ops")
        self.user = User.objects.create(
            username="ops_baseline_user",
            email="ops@test.com",
        )
        self.user.groups.add(self.dept)
        self.company = Company.objects.create(
            full_name="Global Tech Ltd",
            owner=self.user,
            department=self.dept,
            phone="+84901234567",
        )
        self.contact = Contact.objects.create(
            first_name="Alice",
            last_name="Nguyen",
            email="alice@globaltech.com",
            phone="+84901234567",
            company=self.company,
            owner=self.user,
            department=self.dept,
        )
        self.lead = Lead.objects.create(
            first_name="Bob",
            last_name="Tran",
            email="bob@startup.io",
            phone="+84909876543",
            company_name="Startup IO",
            owner=self.user,
            department=self.dept,
        )

    def test_find_contact_by_exact_email(self):
        req = Request.objects.create(
            first_name="Alice",
            last_name="Nguyen",
            request_for="Inquiry for ERP",
            email="alice@globaltech.com",
            owner=self.user,
            department=self.dept,
            pending=True,
        )
        found = req.find_contact_or_lead()
        self.assertTrue(found)
        self.assertEqual(req.contact, self.contact)
        self.assertIsNone(req.lead)
        self.assertEqual(req.company, self.company)

    def test_find_lead_by_exact_email(self):
        req = Request.objects.create(
            first_name="Bob",
            last_name="Tran",
            request_for="Inquiry for CRM",
            email="bob@startup.io",
            owner=self.user,
            department=self.dept,
            pending=True,
        )
        found = req.find_contact_or_lead()
        self.assertTrue(found)
        self.assertEqual(req.lead, self.lead)
        self.assertIsNone(req.contact)

    def test_find_contact_by_phone(self):
        req = Request.objects.create(
            first_name="Alice",
            request_for="Phone callback",
            phone="+84901234567",
            owner=self.user,
            department=self.dept,
            pending=True,
        )
        found = req.find_contact_or_lead()
        self.assertTrue(found)
        self.assertEqual(req.contact, self.contact)
        self.assertEqual(req.company, self.company)

    def test_find_no_match_leaves_fields_none(self):
        req = Request.objects.create(
            first_name="Unknown",
            request_for="Unknown customer",
            email="unknown.customer@example.org",
            phone="+1234567890",
            owner=self.user,
            department=self.dept,
            pending=True,
        )
        found = req.find_contact_or_lead()
        self.assertFalse(found)
        self.assertIsNone(req.contact)
        self.assertIsNone(req.lead)
        self.assertIsNone(req.company)

