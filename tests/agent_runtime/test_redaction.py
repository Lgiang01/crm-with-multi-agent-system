"""
Unit tests for RedactionService in Governance Cockpit (WP1).
Validates PII masking patterns, role-based field redaction, and recursive structures.
"""

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.test import TestCase

from agent_runtime.policy.actor_context import ActorContext
from agent_runtime.services.redaction import (
    DEFAULT_DEPARTMENT_RESTRICTED_FIELDS,
    DEFAULT_SENSITIVE_FIELDS,
    REDACTED_LABEL,
    RedactionService,
)
from common.models import Department

User = get_user_model()


class RedactionServiceTestCase(TestCase):
    """Test suite for PII and role-based field redaction."""

    def setUp(self):
        Group.objects.get_or_create(name='co-workers')
        self.operators_group, _ = Group.objects.get_or_create(name="operators")
        self.chiefs_group, _ = Group.objects.get_or_create(name="chiefs")
        self.managers_group, _ = Group.objects.get_or_create(name="managers")

        self.dept_sales = Department.objects.create(name="Sales Dept")
        self.dept_support = Department.objects.create(name="Support Dept")

        # Admin user
        self.admin_user = User.objects.create_superuser(
            username="admin_user",
            password="password123",
            email="admin@example.com"
        )
        self.admin_ctx = ActorContext.from_user(self.admin_user)

        # Sales Chief
        self.sales_chief = User.objects.create_user(
            username="sales_chief",
            password="password123",
            email="sales_chief@example.com"
        )
        self.sales_chief.groups.add(self.chiefs_group, self.dept_sales)
        self.sales_chief_ctx = ActorContext.from_user(self.sales_chief)

        # Support Chief
        self.support_chief = User.objects.create_user(
            username="support_chief",
            password="password123",
            email="support_chief@example.com"
        )
        self.support_chief.groups.add(self.chiefs_group, self.dept_support)
        self.support_chief_ctx = ActorContext.from_user(self.support_chief)

        # Sales Operator
        self.sales_op = User.objects.create_user(
            username="sales_op",
            password="password123",
            email="sales_op@example.com"
        )
        self.sales_op.groups.add(self.operators_group, self.dept_sales)
        self.sales_op_ctx = ActorContext.from_user(self.sales_op)

    def test_redact_text_vn_phone_numbers(self):
        """Redacts various formats of Vietnamese phone numbers."""
        test_cases = [
            ("Gọi cho tôi số 0901234567 nhé", f"Gọi cho tôi số {REDACTED_LABEL} nhé"),
            ("Liên hệ +84912345678 ngay", f"Liên hệ {REDACTED_LABEL} ngay"),
            ("Số máy bàn hoặc di động 0389876543", f"Số máy bàn hoặc di động {REDACTED_LABEL}"),
            ("Hotline 0795556677", f"Hotline {REDACTED_LABEL}"),
            ("International format 123-456-7890", f"International format {REDACTED_LABEL}"),
        ]
        for raw, expected in test_cases:
            self.assertEqual(RedactionService.redact_text(raw), expected)

    def test_redact_text_emails(self):
        """Redacts email addresses in free text."""
        test_cases = [
            ("Email là client@domain.com cần liên lạc", f"Email là {REDACTED_LABEL} cần liên lạc"),
            ("Gửi đến user.name+tag@sub.domain.vn sớm", f"Gửi đến {REDACTED_LABEL} sớm"),
        ]
        for raw, expected in test_cases:
            self.assertEqual(RedactionService.redact_text(raw), expected)

    def test_redact_text_cccd_and_cmnd(self):
        """Redacts 12-digit CCCD and 9-digit CMND numbers."""
        test_cases = [
            ("CCCD công dân 001099012345 cấp tại HN", f"CCCD công dân {REDACTED_LABEL} cấp tại HN"),
            ("Số CMND cũ là 123456789 nhé", f"Số CMND cũ là {REDACTED_LABEL} nhé"),
        ]
        for raw, expected in test_cases:
            self.assertEqual(RedactionService.redact_text(raw), expected)

    def test_redact_text_credit_cards(self):
        """Redacts 16-digit credit cards with dashes, spaces, or contiguous."""
        test_cases = [
            ("Thanh toán thẻ 4532-1234-5678-9012", f"Thanh toán thẻ {REDACTED_LABEL}"),
            ("Thanh toán thẻ 4532 1234 5678 9012", f"Thanh toán thẻ {REDACTED_LABEL}"),
            ("Thanh toán thẻ 4532123456789012", f"Thanh toán thẻ {REDACTED_LABEL}"),
        ]
        for raw, expected in test_cases:
            self.assertEqual(RedactionService.redact_text(raw), expected)

    def test_redact_text_multiple_pii_entities(self):
        """Redacts text containing mixed PII entities in a single sentence."""
        raw = "Khách hàng Nguyễn Văn A, SĐT 0901234567, email a@test.com, CCCD 001099012345, thẻ 4532-1234-5678-9012."
        redacted = RedactionService.redact_text(raw)
        self.assertNotIn("0901234567", redacted)
        self.assertNotIn("a@test.com", redacted)
        self.assertNotIn("001099012345", redacted)
        self.assertNotIn("4532-1234-5678-9012", redacted)
        self.assertEqual(redacted.count(REDACTED_LABEL), 4)

    def test_redact_text_no_pii_remains_unchanged(self):
        """Text without PII remains untouched."""
        clean_text = "Hợp đồng trị giá 50,000,000 VND đã được phê duyệt cho công ty ABC."
        self.assertEqual(RedactionService.redact_text(clean_text), clean_text)
        self.assertEqual(RedactionService.redact_text(""), "")
        self.assertIsNone(RedactionService.redact_text(None))

    def test_admin_sees_all_fields_unredacted(self):
        """Superuser sees sensitive fields, department-restricted fields, and PII."""
        data = {
            "password": "supersecretpassword",
            "api_key": "sk-1234567890abcdef",
            "department_notes": "Internal sales bonus 10%",
            "internal_commission": 5000000,
            "customer_phone": "0901234567",
            "email": "customer@example.com",
            "deal_name": "Big Contract",
        }

        result = RedactionService.redact_dict(
            data=data,
            actor=self.admin_ctx,
            target_department_id=self.dept_sales.id,
        )

        self.assertEqual(result["password"], "supersecretpassword")
        self.assertEqual(result["api_key"], "sk-1234567890abcdef")
        self.assertEqual(result["department_notes"], "Internal sales bonus 10%")
        self.assertEqual(result["internal_commission"], 5000000)
        self.assertEqual(result["customer_phone"], "0901234567")
        self.assertEqual(result["email"], "customer@example.com")
        self.assertEqual(result["deal_name"], "Big Contract")

    def test_operator_gets_sensitive_dept_and_pii_redacted(self):
        """Standard operator sees sensitive fields, department fields, and PII masked."""
        data = {
            "password": "supersecretpassword",
            "api_key": "sk-1234567890abcdef",
            "department_notes": "Confidential budget",
            "internal_commission": 5000000,
            "notes": "Liên hệ SĐT 0901234567 để chốt deal",
            "email": "customer@example.com",
            "deal_name": "Standard Deal",
        }

        result = RedactionService.redact_dict(
            data=data,
            actor=self.sales_op_ctx,
            target_department_id=self.dept_sales.id,
        )

        # Sensitive keys masked
        self.assertEqual(result["password"], REDACTED_LABEL)
        self.assertEqual(result["api_key"], REDACTED_LABEL)
        # Department restricted keys masked (operator is not chief)
        self.assertEqual(result["department_notes"], REDACTED_LABEL)
        self.assertEqual(result["internal_commission"], REDACTED_LABEL)
        # PII in free text masked
        self.assertEqual(result["notes"], f"Liên hệ SĐT {REDACTED_LABEL} để chốt deal")
        self.assertEqual(result["email"], REDACTED_LABEL)
        # Non-sensitive text preserved
        self.assertEqual(result["deal_name"], "Standard Deal")

    def test_same_department_chief_sees_dept_fields_but_not_sensitive(self):
        """Chief in the same department sees department-restricted fields, but NOT sensitive keys."""
        data = {
            "password": "supersecretpassword",
            "department_notes": "Internal sales bonus 10%",
            "internal_commission": 5000000,
            "deal_name": "Enterprise Deal",
        }

        result = RedactionService.redact_dict(
            data=data,
            actor=self.sales_chief_ctx,
            target_department_id=self.dept_sales.id,
        )

        # Sensitive key still masked
        self.assertEqual(result["password"], REDACTED_LABEL)
        # Same-dept chief can see department-restricted fields
        self.assertEqual(result["department_notes"], "Internal sales bonus 10%")
        self.assertEqual(result["internal_commission"], 5000000)
        self.assertEqual(result["deal_name"], "Enterprise Deal")

    def test_cross_department_chief_has_dept_fields_redacted(self):
        """Chief of another department CANNOT see target department's restricted fields."""
        data = {
            "department_notes": "Internal sales bonus 10%",
            "internal_commission": 5000000,
            "deal_name": "Enterprise Deal",
        }

        result = RedactionService.redact_dict(
            data=data,
            actor=self.support_chief_ctx,
            target_department_id=self.dept_sales.id,  # Support chief viewing Sales data
        )

        self.assertEqual(result["department_notes"], REDACTED_LABEL)
        self.assertEqual(result["internal_commission"], REDACTED_LABEL)
        self.assertEqual(result["deal_name"], "Enterprise Deal")

    def test_recursive_nested_structures(self):
        """Recursively handles nested dictionaries and lists."""
        data = {
            "lead": {
                "profile": {
                    "token": "secret_oauth_token",
                    "contact_phone": "0912345678",
                },
                "audit_logs": [
                    {"event": "login", "secret": "xyz"},
                    {"event": "call", "detail": "Called 0987654321 regarding invoice"},
                ],
            }
        }

        result = RedactionService.redact_dict(
            data=data,
            actor=self.sales_op_ctx,
            target_department_id=self.dept_sales.id,
        )

        self.assertEqual(result["lead"]["profile"]["token"], REDACTED_LABEL)
        self.assertEqual(result["lead"]["profile"]["contact_phone"], REDACTED_LABEL)
        self.assertEqual(result["lead"]["audit_logs"][0]["secret"], REDACTED_LABEL)
        self.assertEqual(
            result["lead"]["audit_logs"][1]["detail"],
            f"Called {REDACTED_LABEL} regarding invoice"
        )
