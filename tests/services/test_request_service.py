"""
Unit & Invariant Tests for Request Domain Service (WP1).
Covers Invariants: REQ-01, REQ-02, REQ-03, REQ-04, DEAL-03, PERM-01, PERM-02.
"""
from django.contrib.auth.models import Group
from common.utils.helpers import get_department_id, USER_MODEL
from crm.models import Company, Contact, Country, Deal, Lead, Output, Product, Request, Stage, CrmEmail
from crm.services.dto import (
    ActorContext,
    CreateRequestDTO,
    ConvertRequestDTO,
    InvariantViolationError,
    PermissionDeniedError,
    StaleRevisionError,
    get_revision,
)
from crm.services.requests import (
    create_request,
    convert_request,
    change_request_owner_or_department,
)
from tests.base_test_classes import BaseTestCase
from tests.crm.test_request_methods import populate_db


class TestRequestService(BaseTestCase):
    """Test suite for crm.services.requests."""

    @classmethod
    def setUpTestData(cls):
        super().setUpTestData()
        populate_db(cls)
        cls.department = Group.objects.get(id=get_department_id(cls.owner))
        cls.country = Country.objects.first()
        cls.product = Product.objects.create(name='Test Product', price=100.00)
        cls.company = Company.objects.create(
            full_name='Test Company',
            country=cls.country,
            department=cls.department,
            owner=cls.owner
        )
        cls.contact = Contact.objects.create(
            first_name='John',
            last_name='Doe',
            company=cls.company,
            department=cls.department,
            owner=cls.owner
        )
        cls.lead = Lead.objects.create(
            first_name='Lead',
            last_name='Person',
            country=cls.country,
            department=cls.department,
            owner=cls.owner
        )

    def setUp(self):
        super().setUp()
        self.actor = ActorContext.from_user(self.owner)

    def test_create_request_happy_path(self):
        dto = CreateRequestDTO(
            request_for="New Website Design",
            first_name="Alice",
            last_name="Smith",
            email="alice@example.com",
            country_id=self.country.id,
            contact_id=self.contact.id,
            product_ids=[self.product.id],
        )
        result = create_request(self.actor, dto)
        self.assertTrue(result.success)
        self.assertIn('request_id', result.data)

        req = Request.objects.get(id=result.data['request_id'])
        self.assertEqual(req.request_for, "New Website Design")
        self.assertEqual(req.contact, self.contact)
        self.assertEqual(req.company, self.company)
        self.assertTrue(req.pending)
        self.assertTrue(req.products.filter(id=self.product.id).exists())

    def test_req_01_invariant_both_contact_and_lead_rejected(self):
        """REQ-01: Disallow contact and lead on same Request."""
        dto = CreateRequestDTO(
            request_for="Invalid Request",
            first_name="Bob",
            contact_id=self.contact.id,
            lead_id=self.lead.id,
        )
        with self.assertRaises(InvariantViolationError):
            create_request(self.actor, dto)

    def test_req_02_and_deal_03_convert_request_to_deal(self):
        """
        REQ-02: Pre-conditions: pending=True, deal is None.
        DEAL-03: Product copied via Output intermediary.
        """
        req = Request.objects.create(
            request_for="Convert Me",
            first_name="Charlie",
            email="charlie@example.com",
            contact=self.contact,
            company=self.company,
            country=self.country,
            owner=self.owner,
            department=self.department,
            pending=True,
        )
        req.products.add(self.product)
        rev = get_revision(req)

        email = CrmEmail.objects.create(
            to="charlie@example.com",
            ticket=req.ticket,
            owner=self.owner,
            department=self.department,
            request=req,
            incoming=True,
            inquiry=True,
        )

        dto = ConvertRequestDTO(
            request_id=req.id,
            expected_revision=rev,
        )
        result = convert_request(self.actor, dto)
        self.assertTrue(result.success)

        req.refresh_from_db()
        self.assertFalse(req.pending)
        self.assertIsNotNone(req.deal)

        deal = req.deal
        self.assertEqual(deal.name, "Convert Me")
        self.assertEqual(deal.contact, self.contact)
        self.assertEqual(deal.company, self.company)
        self.assertEqual(deal.department, self.department)

        # Enforce DEAL-03: Deal has Output linking Product
        outputs = Output.objects.filter(deal=deal)
        self.assertEqual(outputs.count(), 1)
        self.assertEqual(outputs.first().product, self.product)

        # Enforce email ticket update
        email.refresh_from_db()
        self.assertEqual(email.deal, deal)

    def test_req_02_precondition_failure_already_converted(self):
        """REQ-02: Conversion fails if pending=False or deal already exists."""
        req = Request.objects.create(
            request_for="Already Done",
            owner=self.owner,
            department=self.department,
            pending=False,
        )
        dto = ConvertRequestDTO(
            request_id=req.id,
            expected_revision=get_revision(req),
        )
        with self.assertRaises(InvariantViolationError):
            convert_request(self.actor, dto)

    def test_req_04_stale_revision_rejected(self):
        """REQ-04: Stale revision raises StaleRevisionError."""
        req = Request.objects.create(
            request_for="Revision Test",
            owner=self.owner,
            department=self.department,
            pending=True,
        )
        dto = ConvertRequestDTO(
            request_id=req.id,
            expected_revision="stale_revision_token",
        )
        with self.assertRaises(StaleRevisionError):
            convert_request(self.actor, dto)

    def test_req_03_cascade_on_owner_change(self):
        """REQ-03: Changing manager owner cascades to deal, contact, company, email."""
        deal = Deal.objects.create(
            name="Deal for cascade",
            owner=self.owner,
            department=self.department,
            next_step="Initial",
            next_step_date=self.req_date if hasattr(self, 'req_date') else '2026-10-02',
        )
        req = Request.objects.create(
            request_for="Cascade Request",
            first_name="Dana",
            owner=self.owner,
            department=self.department,
            deal=deal,
            contact=self.contact,
            company=self.company,
            pending=True,
        )
        email = CrmEmail.objects.create(
            to="dana@example.com",
            ticket=req.ticket,
            owner=self.owner,
            department=self.department,
            request=req,
            incoming=True,
            inquiry=True,
        )

        new_manager = USER_MODEL.objects.get(username="Darian.Manager.Co-worker.Head.Global")
        rev = get_revision(req)

        result = change_request_owner_or_department(
            actor=self.actor,
            request_id=req.id,
            expected_revision=rev,
            new_owner_id=new_manager.id,
        )
        self.assertTrue(result.success)

        # Verify cascades
        deal.refresh_from_db()
        self.contact.refresh_from_db()
        self.company.refresh_from_db()
        email.refresh_from_db()

        self.assertEqual(deal.owner, new_manager)
        self.assertEqual(self.contact.owner, new_manager)
        self.assertEqual(self.company.owner, new_manager)
        self.assertEqual(email.owner, new_manager)

    def test_perm_02_operator_cross_department_forbidden(self):
        """PERM-02: Operator cannot create or modify cross-department."""
        operator_user = USER_MODEL.objects.get(username="Valeria.Operator.Global")
        operator_actor = ActorContext.from_user(operator_user)

        # Attempt to create request in department 10 (operator is in 9)
        dto = CreateRequestDTO(
            request_for="Cross Dept Request",
            first_name="Eve",
            department_id=10,
        )
        with self.assertRaises(PermissionDeniedError):
            create_request(operator_actor, dto)
