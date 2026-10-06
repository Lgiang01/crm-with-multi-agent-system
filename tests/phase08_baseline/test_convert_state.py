from django.test import TestCase
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.utils import timezone
from common.models import Department
from crm.models import Company, Contact, Lead, Request, Deal, Stage
from crm.services.requests import convert_request
from crm.services.dto import InvariantViolationError, ActorContext, ConvertRequestDTO, get_revision

User = get_user_model()


class ConvertStateBaselineTestCase(TestCase):
    """
    Captures baseline behavior of convert_request() service pre-conditions (REQ-02, REQ-04).
    """

    def setUp(self):
        Group.objects.get_or_create(name="co-workers")
        self.dept = Department.objects.create(name="Enterprise Sales")
        self.user = User.objects.create(
            username="sales_rep_baseline",
            email="sales@test.com",
            is_staff=True,
        )
        self.user.groups.add(self.dept)
        self.actor = ActorContext.from_user(self.user)
        self.company = Company.objects.create(
            full_name="Hero Industries",
            owner=self.user,
            department=self.dept,
        )
        self.contact = Contact.objects.create(
            first_name="Victor",
            last_name="Hero",
            email="victor@hero.com",
            company=self.company,
            owner=self.user,
            department=self.dept,
        )
        self.stage = Stage.objects.create(
            name="Initial Stage",
            department=self.dept,
        )

    def test_convert_fails_if_not_pending(self):
        req = Request.objects.create(
            request_for="Old request",
            contact=self.contact,
            pending=False,
            owner=self.user,
            department=self.dept,
        )
        dto = ConvertRequestDTO(request_id=req.id, expected_revision=get_revision(req))
        with self.assertRaises(InvariantViolationError) as ctx:
            convert_request(self.actor, dto)
        self.assertIn("pending", str(ctx.exception).lower())

    def test_convert_fails_if_already_has_deal(self):
        deal = Deal.objects.create(
            name="Existing Deal",
            contact=self.contact,
            owner=self.user,
            department=self.dept,
            stage=self.stage,
            next_step_date=timezone.now().date(),
        )
        req = Request.objects.create(
            request_for="Request with deal",
            contact=self.contact,
            deal=deal,
            pending=True,
            owner=self.user,
            department=self.dept,
        )
        dto = ConvertRequestDTO(request_id=req.id, expected_revision=get_revision(req))
        with self.assertRaises(InvariantViolationError) as ctx:
            convert_request(self.actor, dto)
        self.assertIn("deal", str(ctx.exception).lower())

    def test_convert_fails_if_duplicate(self):
        req = Request.objects.create(
            request_for="Duplicate request",
            contact=self.contact,
            duplicate=True,
            pending=True,
            owner=self.user,
            department=self.dept,
        )
        dto = ConvertRequestDTO(request_id=req.id, expected_revision=get_revision(req))
        with self.assertRaises(InvariantViolationError) as ctx:
            convert_request(self.actor, dto)
        self.assertIn("duplicate", str(ctx.exception).lower())

    def test_convert_fails_if_case(self):
        req = Request.objects.create(
            request_for="Support case request",
            contact=self.contact,
            case=True,
            pending=True,
            owner=self.user,
            department=self.dept,
        )
        dto = ConvertRequestDTO(request_id=req.id, expected_revision=get_revision(req))
        with self.assertRaises(InvariantViolationError) as ctx:
            convert_request(self.actor, dto)
        self.assertIn("case", str(ctx.exception).lower())

