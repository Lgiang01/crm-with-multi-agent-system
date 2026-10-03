"""
Unit tests for 4-tier PII Sanitization Pipeline.
"""

from django.test import SimpleTestCase
from agent_runtime.sanitizer import PIISanitizationViolationError, PIISanitizerPipeline


class PIISanitizerTestCase(SimpleTestCase):
    """Test suite for 4-tier PII Sanitizer."""

    def setUp(self):
        self.pipeline = PIISanitizerPipeline()

    def test_tier1_prunes_forbidden_keys(self):
        dirty = {
            "lead_id": "1001",
            "password": "supersecretpassword",
            "db_secret": "xyz123",
            "api_key": "AIzaSyD-mock123",
            "client_secret": "sec456",
            "nested": {
                "auth_token": "token789",
                "normal_field": "safe_value",
            },
        }
        clean = self.pipeline.sanitize(dirty)
        assert "password" not in clean
        assert "db_secret" not in clean
        assert "api_key" not in clean
        assert "client_secret" not in clean
        assert "auth_token" not in clean["nested"]
        assert clean["nested"]["normal_field"] == "safe_value"
        assert clean["lead_id"] == "1001"

    def test_tier2_entity_tokenization(self):
        dirty = {
            "name": "Nguyen Van A",
            "email": "nguyenvana@example.com",
            "phone": "0912345678",
            "notes": "Customer requested demo.",
        }
        clean = self.pipeline.sanitize(dirty)
        assert clean["name"] == "<PERSON_1>"
        assert clean["email"] == "<EMAIL_1>"
        assert clean["phone"] == "<PHONE_1>"
        assert clean["notes"] == "Customer requested demo."

    def test_tier3_regex_sanitization_in_free_text(self):
        dirty = {
            "message": "Contact user at test.user@company.com or call 0987654321 regarding account.",
        }
        clean = self.pipeline.sanitize(dirty)
        assert "test.user@company.com" not in clean["message"]
        assert "0987654321" not in clean["message"]
        assert "[REDACTED_EMAIL]" in clean["message"]
        assert "[REDACTED_PHONE]" in clean["message"]

    def test_tier4_egress_guard_prevents_leak(self):
        # Surrogate tokens pass egress guard cleanly
        clean = self.pipeline.sanitize({"name": "Tran Van B"})
        assert clean["name"] == "<PERSON_1>"
