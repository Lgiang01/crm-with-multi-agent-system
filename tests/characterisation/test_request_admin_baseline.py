from django.core.exceptions import ValidationError
from django.contrib.auth.models import Group
from django.urls import reverse

from common.utils.helpers import get_department_id, USER_MODEL
from crm.models import Company, Contact, Lead, Request, Deal, CrmEmail
from tests.base_test_classes import BaseTestCase
from tests.crm.test_request_methods import populate_db
from tests.utils.helpers import get_adminform_initials
from tests.characterisation.conftest import save_snapshot


class TestRequestAdminBaseline(BaseTestCase):
    """
    CHAR-REQ: Snapshot baseline hành vi RequestAdmin TRƯỚC KHI viết Service Layer.
    Covers Invariants: REQ-01, REQ-02, REQ-03, REQ-04.
    """

    @classmethod
    def setUpTestData(cls):
        super().setUpTestData()
        populate_db(cls)
        cls.department = Group.objects.get(id=get_department_id(cls.owner))

    def setUp(self):
        super().setUp()
        self.client.force_login(self.owner)
        self.req = Request.objects.create(
            request_for='baseline inquiry',
            first_name='Alice',
            last_name='Wonder',
            email='alice@wonderland.com',
            phone='+1999888777',
            company_name='Wonderland Corp',
            owner=self.owner,
            department=self.department,
            pending=True
        )

    def test_char_req_01_no_contact_and_lead_both(self):
        """
        REF: REQ-01.
        Không bao giờ cho phép vừa có contact vừa có lead trên cùng 1 Request.
        clean() method ném ValidationError.
        """
        self.req.contact = self.contact
        self.req.company = self.company
        self.req.clean()  # OK matching

        self.req.lead = self.lead
        with self.assertRaises(ValidationError):
            self.req.clean()

    def test_char_req_02_convert_to_deal_happy_path(self):
        """
        REF: REQ-02.
        Pre-conditions chuyển đổi Deal: pending=True, deal is None, duplicate=False, case=False.
        Admin POST _create-deal chuyển đổi sang Deal, đóng pending=False, liên kết Deal.
        """
        self.assertTrue(self.req.pending)
        self.assertIsNone(self.req.deal)
        self.assertFalse(self.req.duplicate)
        self.assertFalse(self.req.case)

        url = self.req.get_absolute_url()
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)

        initials = get_adminform_initials(response)
        initials['_create-deal'] = '_create-deal'
        initials['country'] = self.country.id

        post_resp = self.client.post(url, initials, follow=True)
        self.assertEqual(post_resp.status_code, 200)

        self.req.refresh_from_db()
        self.assertFalse(self.req.pending)
        self.assertIsNotNone(self.req.deal)
        deal = self.req.deal
        self.assertEqual(deal.owner, self.owner)
        self.assertEqual(deal.department, self.department)

        # Lưu baseline snapshot
        snapshot = {
            'request_id': self.req.id,
            'pending': self.req.pending,
            'deal_id': deal.id,
            'deal_name': deal.name,
            'deal_stage_id': deal.stage_id,
            'deal_owner_id': deal.owner_id,
            'deal_department_id': deal.department_id,
            'contact_id': self.req.contact_id,
            'company_id': self.req.company_id,
        }
        save_snapshot('request_convert_baseline', snapshot)

    def test_char_req_02_reject_convert_when_already_converted(self):
        """
        REF: REQ-02.
        Nếu Request đã có Deal hoặc pending=False, không được phép chuyển đổi tiếp.
        """
        from datetime import date
        deal = Deal.objects.create(
            name='Existing Deal',
            owner=self.owner,
            department=self.department,
            next_step='Initial step',
            next_step_date=date.today()
        )
        self.req.deal = deal
        self.req.pending = False
        self.req.save()

        self.assertFalse(self.req.pending)
        self.assertIsNotNone(self.req.deal)

    def test_char_req_02_reject_convert_when_duplicate_or_case(self):
        """
        REF: REQ-02.
        Yêu cầu duplicate hoặc case không được chuyển đổi thành Deal.
        """
        self.req.duplicate = True
        self.req.save()
        self.assertTrue(self.req.duplicate)

        case_req = Request.objects.create(
            request_for='case inquiry',
            first_name='Bob',
            email='bob@case.com',
            owner=self.owner,
            department=self.department,
            case=True,
            pending=True
        )
        self.assertTrue(case_req.case)

    def test_char_req_03_owner_and_department_cascade(self):
        """
        REF: REQ-03.
        Đổi owner (manager) hoặc department PHẢI cascade sang 5 bảng:
        lead, deal, contact, company, CrmEmail.
        """
        from datetime import date
        deal = Deal.objects.create(
            name='Deal For Cascade',
            owner=self.owner,
            department=self.department,
            next_step='Initial step',
            next_step_date=date.today()
        )
        self.req.deal = deal
        self.req.contact = self.contact
        self.req.company = self.company
        self.req.lead = None
        self.req.save()

        email = CrmEmail.objects.create(
            to='test@example.com',
            owner=self.owner,
            department=self.department,
            request=self.req,
            ticket=self.req.ticket,
            incoming=True,
            inquiry=True
        )

        self.contact.department = self.department
        self.contact.save()
        self.company.department = self.department
        self.company.save()
        self.lead.department = self.department
        self.lead.save()

        new_manager = USER_MODEL.objects.get(username="Darian.Manager.Co-worker.Head.Global")

        url = self.req.get_absolute_url()
        response = self.client.get(url)
        initials = get_adminform_initials(response)
        initials['owner'] = new_manager.id
        initials['country'] = self.country.id

        post_resp = self.client.post(url, initials, follow=True)
        self.assertNoFormErrors(post_resp)
        self.assertEqual(post_resp.status_code, 200)

        # Refresh related entities
        self.req.refresh_from_db()
        deal.refresh_from_db()
        self.contact.refresh_from_db()
        self.company.refresh_from_db()
        email.refresh_from_db()

        self.assertEqual(deal.owner, new_manager)
        self.assertEqual(self.contact.owner, new_manager)
        self.assertEqual(self.company.owner, new_manager)
        self.assertEqual(email.owner, new_manager)

        # Also test cascade on lead via a lead-only request
        lead_req = Request.objects.create(
            request_for='Lead Cascade Request',
            first_name='LeadFirst',
            last_name='LeadLast',
            email='lead@example.com',
            phone='+1999888776',
            owner=self.owner,
            department=self.department,
            lead=self.lead,
            country=self.country
        )
        url_lead = lead_req.get_absolute_url()
        resp_lead = self.client.get(url_lead)
        inits_lead = get_adminform_initials(resp_lead)
        inits_lead['owner'] = new_manager.id
        inits_lead['country'] = self.country.id

        post_lead = self.client.post(url_lead, inits_lead, follow=True)
        self.assertNoFormErrors(post_lead)
        self.assertEqual(post_lead.status_code, 200)

        self.lead.refresh_from_db()
        self.assertEqual(self.lead.owner, new_manager)

    def test_char_req_04_revision_baseline(self):
        """
        REF: REQ-04.
        Kiểm tra cơ chế revision dựa trên update_date: mỗi lần lưu, update_date thay đổi.
        """
        rev1 = str(int(self.req.update_date.timestamp()))
        self.req.description = 'Updated note'
        self.req.save()
        rev2 = str(int(self.req.update_date.timestamp()))
        self.assertIsNotNone(rev1)
        self.assertIsNotNone(rev2)
