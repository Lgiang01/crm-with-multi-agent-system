"""
tests/phase06/test_wp4_deeplink_shadow_handoff.py

Test Suite for Phase 06 Work Package 3 (WP3):
Deep Link, Shadow Evaluation & Handoff Lock Specification.

Test Matrix:
- Unit (10 tests):
  1. test_unit_01_shadow_eval_enabled_default
  2. test_unit_02_shadow_eval_disabled_flag
  3. test_unit_03_shadow_eval_custom_fixtures
  4. test_unit_04_handoff_isolation_pending_locked
  5. test_unit_05_handoff_isolation_assigned_locked
  6. test_unit_06_handoff_isolation_resolved_unlocked
  7. test_unit_07_handoff_isolation_dismissed_unlocked
  8. test_unit_08_handoff_isolation_no_case_unlocked
  9. test_unit_09_handoff_isolation_status_summary
  10. test_unit_10_anti_enumeration_returns_same_403

- Contract (6 tests):
  11. test_contract_01_detail_envelope_structure
  12. test_contract_02_detail_data_keys
  13. test_contract_03_handoff_lock_schema
  14. test_contract_04_audit_context_schema
  15. test_contract_05_shadow_evaluation_schema
  16. test_contract_06_both_endpoints_resolve_identically

- Integration (8 tests):
  17. test_integration_01_deal_detail_in_scope_success
  18. test_integration_02_request_detail_in_scope_success
  19. test_integration_03_task_detail_in_scope_success
  20. test_integration_04_run_detail_with_evidence
  21. test_integration_05_proposal_detail_with_citation
  22. test_integration_06_handoff_active_locks_detail_payload
  23. test_integration_07_handoff_resolved_unlocks_detail_payload
  24. test_integration_08_token_auth_header_detail_access

- Security (8 tests):
  25. test_security_01_cross_department_deal_403
  26. test_security_02_cross_department_request_403
  27. test_security_03_sales_reading_other_sales_deal_403
  28. test_security_04_post_method_not_allowed_405
  29. test_security_05_put_method_not_allowed_405
  30. test_security_06_delete_method_not_allowed_405
  31. test_security_07_shadow_eval_zero_db_mutation_verified
  32. test_security_08_redaction_masks_pii_in_detail

- Recovery (6 tests):
  33. test_recovery_01_missing_deal_anti_enumeration_403
  34. test_recovery_02_missing_request_anti_enumeration_403
  35. test_recovery_03_missing_task_anti_enumeration_403
  36. test_recovery_04_shadow_eval_disabled_payload_graceful
  37. test_recovery_05_unsupported_record_type_graceful_403
  38. test_recovery_06_kill_switch_generation_bump_revocation
"""

import hashlib
import json
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.contrib.contenttypes.models import ContentType
from django.core.cache import cache
from django.test import Client, RequestFactory, TestCase, override_settings
from django.utils import timezone

from agent_runtime.models import (
    ActionProposal,
    AgentRelease,
    AgentRun,
    HandoffCase,
    PolicyDecision,
)
from agent_runtime.models.enums import (
    HandoffStatus,
    PolicyVerdict,
    ProposalStatus,
    RiskTier,
    RunStatus,
)
from agent_runtime.services.bff_auth import BFFTokenExchangeService
from agent_runtime.services.handoff_isolation import HandoffIsolationService
from agent_runtime.services.shadow_eval import (
    APPROVED_SHADOW_FIXTURES,
    ShadowEvaluationService,
)
from common.models import Department
from crm.models import Company, Contact, Currency, Deal, Lead, Request, Stage
from tasks.models import Task, TaskStage

User = get_user_model()


class WP4BaseTestCase(TestCase):
    """Common setup fixture for WP3/WP4 tests."""

    def setUp(self):
        super().setUp()
        cache.clear()
        self.client = Client()
        self.factory = RequestFactory()

        # Groups
        self.group_coworkers, _ = Group.objects.get_or_create(name="co-workers")
        self.group_chiefs, _ = Group.objects.get_or_create(name="chiefs")
        self.group_managers, _ = Group.objects.get_or_create(name="managers")
        self.group_operators, _ = Group.objects.get_or_create(name="operators")
        self.group_superoperators, _ = Group.objects.get_or_create(name="superoperators")
        self.group_task_operators, _ = Group.objects.get_or_create(name="task_operators")

        # Departments
        self.dept1 = Department.objects.create(name="Alpha Sales Dept")
        self.dept2 = Department.objects.create(name="Beta Sales Dept")

        # Users
        self.user_admin = User.objects.create_superuser(
            username="admin_wp4", password="password123", email="admin@wp4.local"
        )

        self.user_chief = User.objects.create_user(
            username="chief_wp4", password="password123", email="chief@wp4.local"
        )
        self.user_chief.groups.add(self.group_chiefs, self.dept1)
        self.user_chief.is_chief = True

        self.user_sales1 = User.objects.create_user(
            username="sales1_wp4", password="password123", email="sales1@wp4.local", is_staff=True
        )
        self.user_sales1.groups.add(self.group_managers, self.dept1)
        self.user_sales1.is_manager = True

        self.user_sales2 = User.objects.create_user(
            username="sales2_wp4", password="password123", email="sales2@wp4.local", is_staff=True
        )
        self.user_sales2.groups.add(self.group_managers, self.dept1)
        self.user_sales2.is_manager = True

        self.user_sales_cross = User.objects.create_user(
            username="sales_cross_wp4", password="password123", email="sales_cross@wp4.local", is_staff=True
        )
        self.user_sales_cross.groups.add(self.group_managers, self.dept2)
        self.user_sales_cross.is_manager = True

        self.user_operator1 = User.objects.create_user(
            username="operator1_wp4", password="password123", email="operator1@wp4.local", is_staff=True
        )
        self.user_operator1.groups.add(self.group_operators, self.dept1)
        self.user_operator1.is_operator = True

        self.user_operator2 = User.objects.create_user(
            username="operator2_wp4", password="password123", email="operator2@wp4.local", is_staff=True
        )
        self.user_operator2.groups.add(self.group_operators, self.dept2)
        self.user_operator2.is_operator = True

        # Currencies & Stages
        self.currency, _ = Currency.objects.get_or_create(name="USD")
        self.stage1 = Stage.objects.create(name="Qualification", department=self.dept1, index_number=1)
        self.stage2 = Stage.objects.create(name="Negotiation", department=self.dept2, index_number=1)

        # Deals
        today = timezone.now().date()
        self.deal1 = Deal.objects.create(
            name="Alpha Deal 1",
            ticket="TK-DEAL-001",
            stage=self.stage1,
            department=self.dept1,
            owner=self.user_sales1,
            amount=Decimal("15000.00"),
            currency=self.currency,
            next_step="Send proposal",
            next_step_date=today,
            description="Important client inquiry email: client@corp.com, phone: 0912345678",
        )
        self.deal2 = Deal.objects.create(
            name="Alpha Deal 2",
            ticket="TK-DEAL-002",
            stage=self.stage1,
            department=self.dept1,
            owner=self.user_sales2,
            amount=Decimal("25000.00"),
            currency=self.currency,
            next_step="Initial contact",
            next_step_date=today,
        )
        self.deal_cross = Deal.objects.create(
            name="Beta Deal Cross",
            ticket="TK-DEAL-003",
            stage=self.stage2,
            department=self.dept2,
            owner=self.user_sales_cross,
            amount=Decimal("35000.00"),
            currency=self.currency,
            next_step="Follow up",
            next_step_date=today,
        )

        # Requests
        self.request1 = Request.objects.create(
            request_for="Enterprise License Inquiry",
            first_name="Alice",
            last_name="Nguyen",
            department=self.dept1,
            owner=self.user_sales1,
            ticket="TK-REQ-001",
        )
        self.request_cross = Request.objects.create(
            request_for="Cross Dept Inquiry",
            first_name="Bob",
            last_name="Tran",
            department=self.dept2,
            owner=self.user_sales_cross,
            ticket="TK-REQ-002",
        )

        # Task Stages & Tasks
        self.task_stage = TaskStage.objects.create(name="In Progress", active=True, index_number=1)
        self.task1 = Task.objects.create(
            name="Follow up Alpha Deal",
            stage=self.task_stage,
            owner=self.user_sales1,
        )
        self.task_cross = Task.objects.create(
            name="Follow up Beta Deal",
            stage=self.task_stage,
            owner=self.user_sales_cross,
        )

        # Agent Release & Runs
        self.release = AgentRelease.objects.create(
            name="WP4 Test Release",
            version="2026.10-wp4",
            is_active=True,
            allowed_capabilities=["workspace:read", "deals:read"],
        )

        self.deal_ct = ContentType.objects.get_for_model(Deal)
        self.run1 = AgentRun.objects.create(
            actor=self.user_sales1,
            department=self.dept1,
            target_content_type=self.deal_ct,
            target_object_id=str(self.deal1.id),
            idempotency_key_hash=hashlib.sha256(b"run1-wp4").hexdigest(),
            status=RunStatus.WAITING_HUMAN,
            release=self.release,
            target_revision="rev-initial-deal-1",
            input_event_key="evt_deal_updated_001",
        )

        self.proposal1 = ActionProposal.objects.create(
            run=self.run1,
            tool_call_id="call_wp4_001",
            action_key="crm.update_deal",
            risk_tier=RiskTier.MEDIUM,
            status=ProposalStatus.PROPOSED,
            evidence_revision_ids=["ev_rev_001", "ev_rev_002"],
            sanitized_input={"deal_id": self.deal1.id, "next_step": "Send contract"},
        )

        self.decision1 = PolicyDecision.objects.create(
            run=self.run1,
            proposal=self.proposal1,
            verdict=PolicyVerdict.ALLOW_BOUNDED,
            reason_code="VERDICT_POLICY_PASS",
            policy_version="1.0.0",
        )

        self.handoff1 = HandoffCase.objects.create(
            run=self.run1,
            case_number="HO-WP4-001",
            status=HandoffStatus.PENDING,
            reason_code="REQUIRE_HUMAN_APPROVAL",
            summary="Deal amount exceeds automated threshold.",
        )


# ==============================================================================
# 1. UNIT TESTS (10 tests)
# ==============================================================================
class DeepLinkUnitTests(WP4BaseTestCase):
    """Unit tests for ShadowEvaluationService, HandoffIsolationService, and anti-enumeration."""

    def test_unit_01_shadow_eval_enabled_default(self):
        """ShadowEvaluationService is enabled by default in test/rehearsal."""
        self.assertTrue(ShadowEvaluationService.is_enabled())

    @override_settings(SHADOW_EVALUATION_ENABLED=False)
    def test_unit_02_shadow_eval_disabled_flag(self):
        """ShadowEvaluationService returns disabled payload when SHADOW_EVALUATION_ENABLED=False."""
        self.assertFalse(ShadowEvaluationService.is_enabled())
        res = ShadowEvaluationService.run_shadow_evaluation("deal", self.deal1.id)
        self.assertEqual(res["status"], "disabled")
        self.assertIn("reason", res)
        self.assertEqual(res["record_type"], "deal")

    def test_unit_03_shadow_eval_custom_fixtures(self):
        """ShadowEvaluationService accepts custom fixture data and incorporates metrics."""
        custom_fixture = {
            "benchmark_id": "CUSTOM-BENCH-999",
            "default_metrics": {
                "confidence_score": 0.99,
                "conformance_score": 1.0,
                "latency_ms": 15,
                "token_count": 120,
            },
            "default_suggestions": ["custom_action_1"],
        }
        res = ShadowEvaluationService.run_shadow_evaluation(
            "deal", self.deal1.id, fixture_data=custom_fixture
        )
        self.assertEqual(res["status"], "evaluated")
        self.assertEqual(res["metrics"]["confidence_score"], 0.99)
        self.assertEqual(res["model_output_draft"]["benchmark_id"], "CUSTOM-BENCH-999")
        self.assertIn("custom_action_1", res["model_output_draft"]["suggested_actions"])

    def test_unit_04_handoff_isolation_pending_locked(self):
        """INVAR-P06-05: PENDING HandoffCase locks external send."""
        locked, case = HandoffIsolationService.is_external_send_locked(
            target_type="deal", target_id=self.deal1.id
        )
        self.assertTrue(locked)
        self.assertIsNotNone(case)
        self.assertEqual(case.status, HandoffStatus.PENDING)

    def test_unit_05_handoff_isolation_assigned_locked(self):
        """INVAR-P06-05: ASSIGNED HandoffCase locks external send."""
        self.handoff1.status = HandoffStatus.ASSIGNED
        self.handoff1.save()

        locked, case = HandoffIsolationService.is_external_send_locked(
            target_type="deal", target_id=self.deal1.id
        )
        self.assertTrue(locked)
        self.assertEqual(case.status, HandoffStatus.ASSIGNED)

    def test_unit_06_handoff_isolation_resolved_unlocked(self):
        """INVAR-P06-05: RESOLVED HandoffCase unlocks external send."""
        self.handoff1.status = HandoffStatus.RESOLVED
        self.handoff1.save()

        locked, case = HandoffIsolationService.is_external_send_locked(
            target_type="deal", target_id=self.deal1.id
        )
        self.assertFalse(locked)
        self.assertIsNotNone(case)
        self.assertEqual(case.status, HandoffStatus.RESOLVED)

    def test_unit_07_handoff_isolation_dismissed_unlocked(self):
        """INVAR-P06-05: DISMISSED HandoffCase unlocks external send."""
        self.handoff1.status = HandoffStatus.DISMISSED
        self.handoff1.save()

        locked, case = HandoffIsolationService.is_external_send_locked(
            target_type="deal", target_id=self.deal1.id
        )
        self.assertFalse(locked)
        self.assertEqual(case.status, HandoffStatus.DISMISSED)

    def test_unit_08_handoff_isolation_no_case_unlocked(self):
        """When no handoff case exists, external sending is unlocked."""
        locked, case = HandoffIsolationService.is_external_send_locked(
            target_type="deal", target_id=self.deal2.id
        )
        self.assertFalse(locked)
        self.assertIsNone(case)

    def test_unit_09_handoff_isolation_status_summary(self):
        """get_handoff_status_summary produces required dictionary structure."""
        summary = HandoffIsolationService.get_handoff_status_summary(
            target_type="deal", target_id=self.deal1.id
        )
        self.assertTrue(summary["external_send_locked"])
        self.assertEqual(summary["case_number"], "HO-WP4-001")
        self.assertEqual(summary["status"], HandoffStatus.PENDING)
        self.assertEqual(summary["reason_code"], "REQUIRE_HUMAN_APPROVAL")
        self.assertIn("summary", summary)
        self.assertIn("created_at", summary)

    def test_unit_10_anti_enumeration_returns_same_403(self):
        """Non-existent and out-of-scope targets receive identical HTTP 403 FORBIDDEN_SCOPE."""
        self.client.force_login(self.user_sales1)

        # 1. Non-existent deal ID
        resp_missing = self.client.get("/workspace/deal/999999")
        # 2. Out-of-scope cross-dept deal ID
        resp_cross = self.client.get(f"/workspace/deal/{self.deal_cross.id}")

        self.assertEqual(resp_missing.status_code, 403)
        self.assertEqual(resp_cross.status_code, 403)
        self.assertEqual(resp_missing.json()["error"]["code"], "FORBIDDEN_SCOPE")
        self.assertEqual(resp_cross.json()["error"]["code"], "FORBIDDEN_SCOPE")
        self.assertEqual(
            resp_missing.json()["error"]["message"],
            resp_cross.json()["error"]["message"],
            "Error messages must be indistinguishable to resist enumeration scanning.",
        )


# ==============================================================================
# 2. CONTRACT TESTS (6 tests)
# ==============================================================================
class DeepLinkContractTests(WP4BaseTestCase):
    """Contract tests verifying the detail response payload schemas."""

    def test_contract_01_detail_envelope_structure(self):
        """Detail response strictly satisfies api_success envelope."""
        self.client.force_login(self.user_sales1)
        resp = self.client.get(f"/workspace/deal/{self.deal1.id}")
        self.assertEqual(resp.status_code, 200)
        payload = resp.json()

        self.assertIn("success", payload)
        self.assertTrue(payload["success"])
        self.assertIn("data", payload)
        self.assertIsInstance(payload["data"], dict)
        self.assertIn("error", payload)
        self.assertIsNone(payload["error"])
        self.assertIn("meta", payload)

    def test_contract_02_detail_data_keys(self):
        """Data dictionary contains all 8 required top-level contract keys."""
        self.client.force_login(self.user_sales1)
        resp = self.client.get(f"/workspace/deal/{self.deal1.id}")
        data = resp.json()["data"]

        required_keys = {
            "record_type",
            "record_id",
            "data",
            "target_revision",
            "handoff_lock",
            "shadow_evaluation",
            "audit_context",
            "admin_url",
        }
        self.assertEqual(set(data.keys()), required_keys)
        self.assertEqual(data["record_type"], "deal")
        self.assertEqual(data["record_id"], str(self.deal1.id))

    def test_contract_03_handoff_lock_schema(self):
        """handoff_lock block adheres to expected structure."""
        self.client.force_login(self.user_sales1)
        resp = self.client.get(f"/workspace/deal/{self.deal1.id}")
        lock = resp.json()["data"]["handoff_lock"]

        self.assertIn("external_send_locked", lock)
        self.assertIn("case_number", lock)
        self.assertIn("status", lock)
        self.assertIn("summary", lock)
        self.assertIn("reason_code", lock)
        self.assertIn("created_at", lock)
        self.assertIn("resolved_at", lock)

    def test_contract_04_audit_context_schema(self):
        """audit_context block contains decisions, proposals, evidence, citations."""
        self.client.force_login(self.user_sales1)
        resp = self.client.get(f"/workspace/deal/{self.deal1.id}")
        audit = resp.json()["data"]["audit_context"]

        self.assertIn("run_status", audit)
        self.assertIn("policy_decisions", audit)
        self.assertIn("proposals", audit)
        self.assertIn("evidence", audit)
        self.assertIn("citation", audit)
        self.assertIsInstance(audit["policy_decisions"], list)
        self.assertIsInstance(audit["proposals"], list)
        self.assertIsInstance(audit["evidence"], list)

    def test_contract_05_shadow_evaluation_schema(self):
        """shadow_evaluation block adheres to expected structure."""
        self.client.force_login(self.user_sales1)
        resp = self.client.get(f"/workspace/deal/{self.deal1.id}")
        shadow = resp.json()["data"]["shadow_evaluation"]

        self.assertIn("status", shadow)
        self.assertIn("record_type", shadow)
        self.assertIn("record_id", shadow)
        self.assertIn("metrics", shadow)
        self.assertIn("model_output_draft", shadow)
        self.assertIn("comparison", shadow)
        self.assertIn("evaluated_at", shadow)

    def test_contract_06_both_endpoints_resolve_identically(self):
        """GET /workspace/<type>/<id> and GET /api/v1/workspace/<type>/<id> return identical payload."""
        self.client.force_login(self.user_sales1)
        resp1 = self.client.get(f"/workspace/deal/{self.deal1.id}")
        resp2 = self.client.get(f"/api/v1/workspace/deal/{self.deal1.id}")

        self.assertEqual(resp1.status_code, 200)
        self.assertEqual(resp2.status_code, 200)

        data1 = resp1.json()["data"]
        data2 = resp2.json()["data"]
        # Comparison excluding timestamp microsecond delta in evaluated_at
        data1["shadow_evaluation"].pop("evaluated_at", None)
        data2["shadow_evaluation"].pop("evaluated_at", None)
        self.assertEqual(data1, data2)


# ==============================================================================
# 3. INTEGRATION TESTS (8 tests)
# ==============================================================================
class DeepLinkIntegrationTests(WP4BaseTestCase):
    """Integration tests for all supported types and end-to-end flows."""

    def test_integration_01_deal_detail_in_scope_success(self):
        """Sales 1 accesses own deal successfully with accurate projection and revision."""
        self.client.force_login(self.user_sales1)
        resp = self.client.get(f"/workspace/deal/{self.deal1.id}")
        self.assertEqual(resp.status_code, 200)
        data = resp.json()["data"]

        self.assertEqual(data["data"]["name"], "Alpha Deal 1")
        self.assertEqual(data["data"]["ticket"], "TK-DEAL-001")
        self.assertTrue(len(data["target_revision"]) > 0)
        self.assertIsNotNone(data["admin_url"])
        self.assertIn(f"/crm/deal/{self.deal1.id}/change/", data["admin_url"])

    def test_integration_02_request_detail_in_scope_success(self):
        """Operator 1 accesses in-scope Request 1 successfully."""
        self.client.force_login(self.user_operator1)
        resp = self.client.get(f"/workspace/request/{self.request1.id}")
        self.assertEqual(resp.status_code, 200)
        data = resp.json()["data"]

        self.assertEqual(data["record_type"], "request")
        self.assertEqual(data["data"]["ticket"], "TK-REQ-001")
        self.assertEqual(data["data"]["request_for"], "Enterprise License Inquiry")

    def test_integration_03_task_detail_in_scope_success(self):
        """Sales 1 accesses Task 1 successfully with priority and revision."""
        self.client.force_login(self.user_sales1)
        resp = self.client.get(f"/workspace/task/{self.task1.id}")
        self.assertEqual(resp.status_code, 200)
        data = resp.json()["data"]

        self.assertEqual(data["record_type"], "task")
        self.assertEqual(data["data"]["name"], "Follow up Alpha Deal")
        self.assertTrue(len(data["target_revision"]) > 0)

    def test_integration_04_run_detail_with_evidence(self):
        """Chief accesses AgentRun 1, verifying audit context and policy decisions."""
        self.client.force_login(self.user_chief)
        resp = self.client.get(f"/workspace/run/{self.run1.id}")
        self.assertEqual(resp.status_code, 200)
        data = resp.json()["data"]

        self.assertEqual(data["record_type"], "run")
        self.assertEqual(data["data"]["status"], RunStatus.WAITING_HUMAN)
        audit = data["audit_context"]
        self.assertEqual(len(audit["policy_decisions"]), 1)
        self.assertEqual(audit["policy_decisions"][0]["verdict"], PolicyVerdict.ALLOW_BOUNDED)
        self.assertIn("ev_rev_001", audit["evidence"])

    def test_integration_05_proposal_detail_with_citation(self):
        """Chief accesses ActionProposal 1, verifying citations and evidence provenance."""
        self.client.force_login(self.user_chief)
        resp = self.client.get(f"/workspace/proposal/{self.proposal1.id}")
        self.assertEqual(resp.status_code, 200)
        data = resp.json()["data"]

        self.assertEqual(data["record_type"], "proposal")
        self.assertEqual(data["data"]["action_key"], "crm.update_deal")
        audit = data["audit_context"]
        self.assertIn("ev_rev_001", audit["citation"])

    def test_integration_06_handoff_active_locks_detail_payload(self):
        """When HandoffCase is PENDING, handoff_lock reflects external_send_locked=True."""
        self.client.force_login(self.user_sales1)
        resp = self.client.get(f"/workspace/deal/{self.deal1.id}")
        self.assertTrue(resp.json()["data"]["handoff_lock"]["external_send_locked"])

    def test_integration_07_handoff_resolved_unlocks_detail_payload(self):
        """When HandoffCase is RESOLVED, handoff_lock reflects external_send_locked=False."""
        self.handoff1.status = HandoffStatus.RESOLVED
        self.handoff1.save()

        self.client.force_login(self.user_sales1)
        resp = self.client.get(f"/workspace/deal/{self.deal1.id}")
        self.assertFalse(resp.json()["data"]["handoff_lock"]["external_send_locked"])
        self.assertEqual(resp.json()["data"]["handoff_lock"]["status"], HandoffStatus.RESOLVED)

    def test_integration_08_token_auth_header_detail_access(self):
        """Client with valid X-BFF-Token header accesses detail endpoint without cookie."""
        binding, raw_token = BFFTokenExchangeService.create_session_binding(
            actor=self.user_sales1
        )
        unauth_client = Client()
        resp = unauth_client.get(
            f"/workspace/deal/{self.deal1.id}",
            HTTP_X_BFF_TOKEN=raw_token,
        )
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.json()["data"]["data"]["ticket"], "TK-DEAL-001")


# ==============================================================================
# 4. SECURITY TESTS (8 tests)
# ==============================================================================
class DeepLinkSecurityTests(WP4BaseTestCase):
    """Security tests verifying ACL boundaries, zero mutation, and HTTP methods."""

    def test_security_01_cross_department_deal_403(self):
        """PERM-02: Sales 1 in Dept 1 cannot access Deal in Dept 2."""
        self.client.force_login(self.user_sales1)
        resp = self.client.get(f"/workspace/deal/{self.deal_cross.id}")
        self.assertEqual(resp.status_code, 403)
        self.assertEqual(resp.json()["error"]["code"], "FORBIDDEN_SCOPE")

    def test_security_02_cross_department_request_403(self):
        """PERM-02: Operator 1 in Dept 1 cannot access Request in Dept 2."""
        self.client.force_login(self.user_operator1)
        resp = self.client.get(f"/workspace/request/{self.request_cross.id}")
        self.assertEqual(resp.status_code, 403)
        self.assertEqual(resp.json()["error"]["code"], "FORBIDDEN_SCOPE")

    def test_security_03_sales_reading_other_sales_deal_403(self):
        """Sales 1 cannot access Deal 2 owned by Sales 2 in My Work."""
        self.client.force_login(self.user_sales1)
        resp = self.client.get(f"/workspace/deal/{self.deal2.id}")
        self.assertEqual(resp.status_code, 403)
        self.assertEqual(resp.json()["error"]["code"], "FORBIDDEN_SCOPE")

    def test_security_04_post_method_not_allowed_405(self):
        """POST method on detail endpoint is strictly forbidden (HTTP 405)."""
        self.client.force_login(self.user_sales1)
        resp = self.client.post(f"/workspace/deal/{self.deal1.id}", data={"name": "Hacked"})
        self.assertEqual(resp.status_code, 405)

    def test_security_05_put_method_not_allowed_405(self):
        """PUT method on detail endpoint is strictly forbidden (HTTP 405)."""
        self.client.force_login(self.user_sales1)
        resp = self.client.put(f"/workspace/deal/{self.deal1.id}", data="{}")
        self.assertEqual(resp.status_code, 405)

    def test_security_06_delete_method_not_allowed_405(self):
        """DELETE method on detail endpoint is strictly forbidden (HTTP 405)."""
        self.client.force_login(self.user_sales1)
        resp = self.client.delete(f"/workspace/deal/{self.deal1.id}")
        self.assertEqual(resp.status_code, 405)

    def test_security_07_shadow_eval_zero_db_mutation_verified(self):
        """INVAR-P06-02: Shadow evaluation strictly produces ZERO database mutations."""
        counts_before = {
            "deal": Deal.objects.count(),
            "request": Request.objects.count(),
            "task": Task.objects.count(),
            "lead": Lead.objects.count(),
            "company": Company.objects.count(),
            "contact": Contact.objects.count(),
        }

        # Run shadow evaluation multiple times across different types
        ShadowEvaluationService.run_shadow_evaluation("deal", self.deal1.id)
        ShadowEvaluationService.run_shadow_evaluation("request", self.request1.id)
        ShadowEvaluationService.run_shadow_evaluation("task", self.task1.id)

        counts_after = {
            "deal": Deal.objects.count(),
            "request": Request.objects.count(),
            "task": Task.objects.count(),
            "lead": Lead.objects.count(),
            "company": Company.objects.count(),
            "contact": Contact.objects.count(),
        }

        self.assertEqual(
            counts_before,
            counts_after,
            "INVAR-P06-02 Violation: Shadow evaluation mutated domain tables!",
        )

    def test_security_08_redaction_masks_pii_in_detail(self):
        """RedactionService masks PII (email, phone) in detail description for non-admin."""
        self.client.force_login(self.user_sales1)
        resp = self.client.get(f"/workspace/deal/{self.deal1.id}")
        self.assertEqual(resp.status_code, 200)
        desc = resp.json()["data"]["data"]["description"]

        self.assertNotIn("client@corp.com", desc)
        self.assertNotIn("0912345678", desc)
        self.assertIn("[REDACTED]", desc)


# ==============================================================================
# 5. RECOVERY TESTS (6 tests)
# ==============================================================================
class DeepLinkRecoveryTests(WP4BaseTestCase):
    """Recovery and edge case tests."""

    def test_recovery_01_missing_deal_anti_enumeration_403(self):
        """Missing deal ID returns graceful HTTP 403 FORBIDDEN_SCOPE."""
        self.client.force_login(self.user_sales1)
        resp = self.client.get("/workspace/deal/888888")
        self.assertEqual(resp.status_code, 403)
        self.assertEqual(resp.json()["error"]["code"], "FORBIDDEN_SCOPE")

    def test_recovery_02_missing_request_anti_enumeration_403(self):
        """Missing request ID returns graceful HTTP 403 FORBIDDEN_SCOPE."""
        self.client.force_login(self.user_operator1)
        resp = self.client.get("/workspace/request/888888")
        self.assertEqual(resp.status_code, 403)
        self.assertEqual(resp.json()["error"]["code"], "FORBIDDEN_SCOPE")

    def test_recovery_03_missing_task_anti_enumeration_403(self):
        """Missing task ID returns graceful HTTP 403 FORBIDDEN_SCOPE."""
        self.client.force_login(self.user_sales1)
        resp = self.client.get("/workspace/task/888888")
        self.assertEqual(resp.status_code, 403)
        self.assertEqual(resp.json()["error"]["code"], "FORBIDDEN_SCOPE")

    @override_settings(SHADOW_EVALUATION_ENABLED=False)
    def test_recovery_04_shadow_eval_disabled_payload_graceful(self):
        """When shadow evaluation is disabled, detail endpoint still succeeds with status=disabled."""
        self.client.force_login(self.user_sales1)
        resp = self.client.get(f"/workspace/deal/{self.deal1.id}")
        self.assertEqual(resp.status_code, 200)
        shadow = resp.json()["data"]["shadow_evaluation"]
        self.assertEqual(shadow["status"], "disabled")

    def test_recovery_05_unsupported_record_type_graceful_403(self):
        """Unsupported record type returns HTTP 403 FORBIDDEN_SCOPE."""
        self.client.force_login(self.user_sales1)
        resp = self.client.get("/workspace/unsupported_type/123")
        self.assertEqual(resp.status_code, 403)
        self.assertEqual(resp.json()["error"]["code"], "FORBIDDEN_SCOPE")

    @override_settings(BFF_AUDIENCE_GENERATION=2)
    def test_recovery_06_kill_switch_generation_bump_revocation(self):
        """Bumping audience generation instantly revokes previous BFF tokens with 401."""
        # Token generated under generation 1
        with override_settings(BFF_AUDIENCE_GENERATION=1):
            binding, raw_token = BFFTokenExchangeService.create_session_binding(
                actor=self.user_sales1
            )

        # Request executed when generation is bumped to 2
        unauth_client = Client()
        resp = unauth_client.get(
            f"/workspace/deal/{self.deal1.id}",
            HTTP_X_BFF_TOKEN=raw_token,
        )
        self.assertEqual(resp.status_code, 401)
        self.assertEqual(resp.json()["error"]["code"], "SESSION_REVOKED")

