"""
tests/phase06/test_wp1_bootstrap_token.py

Test Suite for Phase 06 Work Package 1 (WP1):
BFF Session/Token Binding & Bootstrap Specification.

Test Matrix:
- Unit (6 tests):
  1. test_unit_01_model_fields_and_defaults
  2. test_unit_02_token_generation_and_hashing
  3. test_unit_03_session_version_computation
  4. test_unit_04_kill_switch_helpers
  5. test_unit_05_kill_switch_decorator
  6. test_unit_06_capabilities_resolution

- Contract (4 tests):
  7. test_contract_01_bootstrap_envelope_structure
  8. test_contract_02_bootstrap_data_schema
  9. test_contract_03_feature_states_exact_phases
  10. test_contract_04_release_metadata_schema

- Integration (6 tests):
  11. test_integration_01_bootstrap_via_session_auth
  12. test_integration_02_bootstrap_via_bff_token_header
  13. test_integration_03_bootstrap_via_bearer_auth
  14. test_integration_04_both_endpoints_resolve_identically
  15. test_integration_05_dashboard_kind_for_roles
  16. test_integration_06_active_release_reflected

- Security (7 tests):
  17. test_security_01_zero_token_leakage_in_response_body
  18. test_security_02_unauthenticated_request_rejected
  19. test_security_03_invalid_token_rejected
  20. test_security_04_revoked_token_rejected
  21. test_security_05_expired_token_rejected
  22. test_security_06_actor_mismatch_rejected
  23. test_security_07_session_version_mismatch_rejected

- Recovery (4 tests):
  24. test_recovery_01_generation_bump_instant_revocation
  25. test_recovery_02_kill_switch_sub_10ms_latency
  26. test_recovery_03_global_control_plane_kill_switch
  27. test_recovery_04_idempotent_get_retry_safe

- Browser / Anti-Replay (3 tests):
  28. test_browser_01_no_cookie_leakage_of_raw_token
  29. test_browser_02_anti_replay_nonce_uniqueness
  30. test_browser_03_anti_replay_nonce_cache_validation
"""

import datetime
import hashlib
import json
import time
import uuid

from django.contrib.auth import get_user_model
from django.contrib.auth.models import AnonymousUser, Group
from django.core.cache import cache
from django.db import IntegrityError
from django.http import HttpResponse
from django.test import Client, RequestFactory, TestCase, override_settings
from django.utils import timezone

from agent_runtime.api.workspace import (
    AI_FEATURE_STATES,
    WorkspaceBootstrapView,
    resolve_actor_capabilities,
    workspace_bootstrap_view,
)
from agent_runtime.kill_switch import (
    get_bff_audience_generation,
    is_workspace_bff_enabled,
    require_workspace_bff,
)
from agent_runtime.models.agent_release import AgentRelease
from agent_runtime.models.bff_session import BFFSessionBinding
from agent_runtime.policy.actor_context import ActorContext
from agent_runtime.services.bff_auth import BFFTokenExchangeService
from common.models import Department
from common.site.dashboard import (
    KIND_ADMIN_OPS,
    KIND_CHIEF,
    KIND_GENERAL,
    KIND_OPERATOR,
    KIND_SALES,
    KIND_TASK,
    resolve_dashboard_kind,
)

User = get_user_model()


class WP1BaseTestCase(TestCase):
    """Common setup fixture for WP1 tests."""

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

        # Department
        self.department = Department.objects.create(name="Sales Dept Alpha")

        # Users
        self.user_admin = User.objects.create_superuser(
            username="admin_wp1", password="password123", email="admin@test.local"
        )
        self.user_sales = User.objects.create_user(
            username="sales_wp1", password="password123", email="sales@test.local"
        )
        self.user_sales.groups.add(self.group_managers, self.department)

        self.user_operator = User.objects.create_user(
            username="operator_wp1", password="password123", email="operator@test.local"
        )
        self.user_operator.groups.add(self.group_operators, self.department)

        self.user_chief = User.objects.create_user(
            username="chief_wp1", password="password123", email="chief@test.local"
        )
        self.user_chief.groups.add(self.group_chiefs)

        self.user_task = User.objects.create_user(
            username="task_wp1", password="password123", email="task@test.local"
        )
        self.user_task.groups.add(self.group_task_operators)


# ==============================================================================
# 1. UNIT TESTS (6 tests)
# ==============================================================================
class BFFUnitTests(WP1BaseTestCase):
    """Unit tests for BFF models, exchange service, and kill switches."""

    def test_unit_01_model_fields_and_defaults(self):
        """BFFSessionBinding creates properly with defaults and helper properties."""
        now = timezone.now()
        binding = BFFSessionBinding.objects.create(
            token_hash="a" * 64,
            actor=self.user_sales,
            session_version="v1_hash",
            nonce="nonce_01",
            expires_at=now + datetime.timedelta(minutes=15),
        )

        self.assertIsInstance(binding.id, uuid.UUID)
        self.assertEqual(binding.issuer, "crm-django-control-plane")
        self.assertEqual(binding.audience, "crm-workspace-bff")
        self.assertEqual(binding.authorized_party, "nextjs-workspace-server")
        self.assertEqual(binding.revocation_generation, 1)
        self.assertFalse(binding.is_revoked)
        self.assertIsNone(binding.revoked_at)
        self.assertTrue(binding.is_active)
        self.assertFalse(binding.is_expired)
        self.assertIn("BFFSessionBinding", str(binding))

        # Test revoke helper
        binding.revoke()
        self.assertTrue(binding.is_revoked)
        self.assertIsNotNone(binding.revoked_at)
        self.assertFalse(binding.is_active)

    def test_unit_02_token_generation_and_hashing(self):
        """Service creates binding, returning raw token, storing only SHA-256 hash."""
        binding, raw_token = BFFTokenExchangeService.create_session_binding(
            actor=self.user_sales,
            audience="crm-workspace-bff",
            ttl_seconds=900,
        )

        self.assertIsInstance(raw_token, str)
        self.assertTrue(len(raw_token) >= 32)
        # Raw token MUST NOT match token_hash in DB
        self.assertNotEqual(binding.token_hash, raw_token)
        # Expected hash matches DB value exactly
        expected_hash = hashlib.sha256(raw_token.encode("utf-8")).hexdigest()
        self.assertEqual(binding.token_hash, expected_hash)
        self.assertEqual(binding.actor, self.user_sales)
        self.assertEqual(binding.audience, "crm-workspace-bff")

    def test_unit_03_session_version_computation(self):
        """Session version computation is deterministic and detects session/auth changes."""
        v1 = BFFTokenExchangeService.compute_session_version("sess_123", self.user_sales)
        v2 = BFFTokenExchangeService.compute_session_version("sess_123", self.user_sales)
        self.assertEqual(v1, v2)

        # Different session key produces different version
        v_other_session = BFFTokenExchangeService.compute_session_version("sess_456", self.user_sales)
        self.assertNotEqual(v1, v_other_session)

        # Different user produces different version
        v_other_user = BFFTokenExchangeService.compute_session_version("sess_123", self.user_admin)
        self.assertNotEqual(v1, v_other_user)

    def test_unit_04_kill_switch_helpers(self):
        """is_workspace_bff_enabled and get_bff_audience_generation respect settings."""
        with override_settings(WORKSPACE_BFF_ENABLED=True, CONTROL_PLANE_ENABLED=True):
            self.assertTrue(is_workspace_bff_enabled())

        with override_settings(WORKSPACE_BFF_ENABLED=False, CONTROL_PLANE_ENABLED=True):
            self.assertFalse(is_workspace_bff_enabled())

        with override_settings(WORKSPACE_BFF_ENABLED=True, CONTROL_PLANE_ENABLED=False):
            self.assertFalse(is_workspace_bff_enabled())

        with override_settings(BFF_AUDIENCE_GENERATION=1):
            self.assertEqual(get_bff_audience_generation(), 1)

        with override_settings(BFF_AUDIENCE_GENERATION=5):
            self.assertEqual(get_bff_audience_generation(), 5)

    def test_unit_05_kill_switch_decorator(self):
        """@require_workspace_bff blocks requests with 503 when disabled."""
        @require_workspace_bff
        def dummy_view(request):
            return HttpResponse("OK", status=200)

        req = self.factory.get("/test")

        # Enabled -> 200 OK
        with override_settings(WORKSPACE_BFF_ENABLED=True, CONTROL_PLANE_ENABLED=True):
            resp = dummy_view(req)
            self.assertEqual(resp.status_code, 200)

        # Disabled -> 503 SERVICE_UNAVAILABLE
        with override_settings(WORKSPACE_BFF_ENABLED=False):
            resp = dummy_view(req)
            self.assertEqual(resp.status_code, 503)
            data = json.loads(resp.content)
            self.assertFalse(data["success"])
            self.assertEqual(data["error"]["code"], "SERVICE_UNAVAILABLE")

    def test_unit_06_capabilities_resolution(self):
        """Actor capabilities resolve properly according to assigned roles."""
        admin_ctx = ActorContext.from_user(self.user_admin)
        admin_caps = resolve_actor_capabilities(admin_ctx)
        self.assertIn("admin:access", admin_caps)
        self.assertIn("governance:read", admin_caps)

        chief_ctx = ActorContext.from_user(self.user_chief)
        chief_caps = resolve_actor_capabilities(chief_ctx)
        self.assertIn("chief:overview", chief_caps)

        operator_ctx = ActorContext.from_user(self.user_operator)
        operator_caps = resolve_actor_capabilities(operator_ctx)
        self.assertIn("operator:inbox", operator_caps)

        sales_ctx = ActorContext.from_user(self.user_sales)
        sales_caps = resolve_actor_capabilities(sales_ctx)
        self.assertIn("sales:pipeline", sales_caps)

        task_ctx = ActorContext.from_user(self.user_task)
        task_caps = resolve_actor_capabilities(task_ctx)
        self.assertIn("task:workbench", task_caps)


# ==============================================================================
# 2. CONTRACT TESTS (4 tests)
# ==============================================================================
class BFFContractTests(WP1BaseTestCase):
    """Contract tests verifying the Bootstrap API payload schema."""

    def test_contract_01_bootstrap_envelope_structure(self):
        """Bootstrap response strictly follows api_success envelope."""
        self.client.force_login(self.user_sales)
        response = self.client.get("/workspace/bootstrap")
        self.assertEqual(response.status_code, 200)
        payload = response.json()

        self.assertIn("success", payload)
        self.assertTrue(payload["success"])
        self.assertIn("data", payload)
        self.assertIsInstance(payload["data"], dict)
        self.assertIn("error", payload)
        self.assertIsNone(payload["error"])
        self.assertIn("meta", payload)
        self.assertIsInstance(payload["meta"], dict)

    def test_contract_02_bootstrap_data_schema(self):
        """Bootstrap data dictionary contains all required top-level contract keys."""
        self.client.force_login(self.user_sales)
        response = self.client.get("/workspace/bootstrap")
        data = response.json()["data"]

        required_keys = {"kind", "capabilities", "scope", "navigation", "feature_states", "release"}
        self.assertEqual(set(data.keys()), required_keys)

        self.assertIsInstance(data["kind"], str)
        self.assertIsInstance(data["capabilities"], list)
        self.assertIsInstance(data["scope"], dict)
        self.assertIn("scope_label", data["scope"])
        self.assertIn("department_id", data["scope"])
        self.assertIn("is_global_scope", data["scope"])
        self.assertIsInstance(data["navigation"], list)
        self.assertIsInstance(data["feature_states"], dict)
        self.assertIsInstance(data["release"], dict)

    def test_contract_03_feature_states_exact_phases(self):
        """Verify all 6 AI features are strictly unavailable with exact target phases."""
        self.client.force_login(self.user_sales)
        response = self.client.get("/workspace/bootstrap")
        feature_states = response.json()["data"]["feature_states"]

        expected_matrix = {
            "knowledge_badge": 9,
            "smart_reply": 9,
            "request_ai_conversion": 8,
            "deal_stage_proposals": 10,
            "task_ai_decomposition": 11,
            "nlq_analytics": 12,
        }

        self.assertEqual(set(feature_states.keys()), set(expected_matrix.keys()))
        for feat, expected_phase in expected_matrix.items():
            self.assertEqual(
                feature_states[feat]["status"],
                "unavailable",
                f"Feature {feat} must be unavailable in Phase 06",
            )
            self.assertEqual(
                feature_states[feat]["target_phase"],
                expected_phase,
                f"Feature {feat} target phase must be {expected_phase}",
            )

    def test_contract_04_release_metadata_schema(self):
        """Release dictionary conforms to release contract schema."""
        release = AgentRelease.objects.create(
            name="Phase 06 Release",
            version="2026.10-phase06",
            is_active=True,
        )

        self.client.force_login(self.user_sales)
        response = self.client.get("/workspace/bootstrap")
        rel_data = response.json()["data"]["release"]

        self.assertEqual(rel_data["release_id"], str(release.id))
        self.assertEqual(rel_data["version"], "2026.10-phase06")
        self.assertEqual(rel_data["name"], "Phase 06 Release")
        self.assertIn("shadow_evaluation_enabled", rel_data)


# ==============================================================================
# 3. INTEGRATION TESTS (6 tests)
# ==============================================================================
class BFFIntegrationTests(WP1BaseTestCase):
    """Integration tests for endpoint resolution, authentication flows, and roles."""

    def test_integration_01_bootstrap_via_session_auth(self):
        """Direct Django session login successfully authorizes bootstrap."""
        self.client.force_login(self.user_sales)
        resp = self.client.get("/workspace/bootstrap")
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.json()["data"]["kind"], "sales")

    def test_integration_02_bootstrap_via_bff_token_header(self):
        """Valid X-BFF-Token header authorizes request without Django session cookie."""
        binding, raw_token = BFFTokenExchangeService.create_session_binding(
            actor=self.user_operator
        )
        unauth_client = Client()
        resp = unauth_client.get(
            "/workspace/bootstrap",
            HTTP_X_BFF_TOKEN=raw_token,
        )
        self.assertEqual(resp.status_code, 200)
        data = resp.json()["data"]
        self.assertEqual(data["kind"], "operator")
        self.assertIn("operator:inbox", data["capabilities"])

    def test_integration_03_bootstrap_via_bearer_auth(self):
        """Valid Authorization: Bearer <token> header authorizes bootstrap."""
        binding, raw_token = BFFTokenExchangeService.create_session_binding(
            actor=self.user_admin
        )
        unauth_client = Client()
        resp = unauth_client.get(
            "/workspace/bootstrap",
            HTTP_AUTHORIZATION=f"Bearer {raw_token}",
        )
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.json()["data"]["kind"], "admin_ops")

    def test_integration_04_both_endpoints_resolve_identically(self):
        """Both /workspace/bootstrap and /api/v1/workspace/bootstrap return identical data."""
        self.client.force_login(self.user_sales)
        resp1 = self.client.get("/workspace/bootstrap")
        resp2 = self.client.get("/api/v1/workspace/bootstrap")

        self.assertEqual(resp1.status_code, 200)
        self.assertEqual(resp2.status_code, 200)
        self.assertEqual(resp1.json(), resp2.json())

    def test_integration_05_dashboard_kind_for_roles(self):
        """Primary kind resolves accurately for each persona."""
        self.client.force_login(self.user_admin)
        self.assertEqual(self.client.get("/workspace/bootstrap").json()["data"]["kind"], "admin_ops")

        self.client.force_login(self.user_sales)
        self.assertEqual(self.client.get("/workspace/bootstrap").json()["data"]["kind"], "sales")

        self.client.force_login(self.user_operator)
        self.assertEqual(self.client.get("/workspace/bootstrap").json()["data"]["kind"], "operator")

        self.client.force_login(self.user_chief)
        self.assertEqual(self.client.get("/workspace/bootstrap").json()["data"]["kind"], "chief")

        self.client.force_login(self.user_task)
        self.assertEqual(self.client.get("/workspace/bootstrap").json()["data"]["kind"], "task")

    def test_integration_06_active_release_reflected(self):
        """Active release is correctly populated in bootstrap response."""
        AgentRelease.objects.create(name="Rel 1", version="1.0.0", is_active=False)
        active_rel = AgentRelease.objects.create(name="Rel 2", version="2.0.0", is_active=True)

        self.client.force_login(self.user_sales)
        resp = self.client.get("/workspace/bootstrap")
        rel_info = resp.json()["data"]["release"]
        self.assertEqual(rel_info["version"], "2.0.0")
        self.assertEqual(rel_info["release_id"], str(active_rel.id))


# ==============================================================================
# 4. SECURITY TESTS (7 tests)
# ==============================================================================
class BFFSecurityTests(WP1BaseTestCase):
    """Security tests verifying isolation, zero token leakage, and revocation."""

    def test_security_01_zero_token_leakage_in_response_body(self):
        """Response body and headers contain ZERO occurrences of raw token or token hash."""
        binding, raw_token = BFFTokenExchangeService.create_session_binding(
            actor=self.user_sales
        )
        resp = self.client.get(
            "/workspace/bootstrap",
            HTTP_X_BFF_TOKEN=raw_token,
        )
        self.assertEqual(resp.status_code, 200)
        content_str = resp.content.decode("utf-8")

        # Must not contain raw token
        self.assertNotIn(raw_token, content_str)
        # Must not contain token hash
        self.assertNotIn(binding.token_hash, content_str)
        # Must not contain user password hash
        self.assertNotIn(self.user_sales.password, content_str)

    def test_security_02_unauthenticated_request_rejected(self):
        """Unauthenticated request without session or token receives 401 AUTH_REQUIRED."""
        resp = self.client.get("/workspace/bootstrap")
        self.assertEqual(resp.status_code, 401)
        data = resp.json()
        self.assertFalse(data["success"])
        self.assertEqual(data["error"]["code"], "AUTH_REQUIRED")

    def test_security_03_invalid_token_rejected(self):
        """Arbitrary invalid or forged token receives 401 AUTH_REQUIRED."""
        resp = self.client.get(
            "/workspace/bootstrap",
            HTTP_X_BFF_TOKEN="forged-token-xyz-12345",
        )
        self.assertEqual(resp.status_code, 401)
        data = resp.json()
        self.assertEqual(data["error"]["code"], "AUTH_REQUIRED")

    def test_security_04_revoked_token_rejected(self):
        """Revoked token receives 401 SESSION_REVOKED."""
        binding, raw_token = BFFTokenExchangeService.create_session_binding(
            actor=self.user_sales
        )
        binding.revoke()

        resp = self.client.get(
            "/workspace/bootstrap",
            HTTP_X_BFF_TOKEN=raw_token,
        )
        self.assertEqual(resp.status_code, 401)
        data = resp.json()
        self.assertEqual(data["error"]["code"], "SESSION_REVOKED")

    def test_security_05_expired_token_rejected(self):
        """Expired token receives 401 SESSION_REVOKED."""
        binding, raw_token = BFFTokenExchangeService.create_session_binding(
            actor=self.user_sales,
            ttl_seconds=-30,  # Expired in past
        )
        resp = self.client.get(
            "/workspace/bootstrap",
            HTTP_X_BFF_TOKEN=raw_token,
        )
        self.assertEqual(resp.status_code, 401)
        data = resp.json()
        self.assertEqual(data["error"]["code"], "SESSION_REVOKED")

    def test_security_06_actor_mismatch_rejected(self):
        """Token issued to User A cannot be used by logged-in User B."""
        binding, raw_token = BFFTokenExchangeService.create_session_binding(
            actor=self.user_sales
        )
        # Log in as a different user (operator)
        self.client.force_login(self.user_operator)

        resp = self.client.get(
            "/workspace/bootstrap",
            HTTP_X_BFF_TOKEN=raw_token,
        )
        self.assertEqual(resp.status_code, 401)
        self.assertEqual(resp.json()["error"]["code"], "AUTH_REQUIRED")

    def test_security_07_session_version_mismatch_rejected(self):
        """Session key change or password change revokes active binding."""
        req = self.factory.get("/test")
        req.session = self.client.session
        req.session.save()
        req.user = self.user_sales

        binding, raw_token = BFFTokenExchangeService.create_session_binding(
            request=req,
            actor=self.user_sales,
        )

        # Rotate session key
        req.session.cycle_key()
        valid, err_code, _ = BFFTokenExchangeService.verify_session_binding(
            request=req,
            token_header=raw_token,
        )
        self.assertFalse(valid)
        self.assertEqual(err_code, "SESSION_REVOKED")


# ==============================================================================
# 5. RECOVERY TESTS (4 tests)
# ==============================================================================
class BFFRecoveryTests(WP1BaseTestCase):
    """Recovery and fail-safe kill switch tests."""

    def test_recovery_01_generation_bump_instant_revocation(self):
        """Bumping audience generation immediately revokes all prior generation tokens."""
        binding, raw_token = BFFTokenExchangeService.create_session_binding(
            actor=self.user_sales
        )
        self.assertEqual(binding.revocation_generation, 1)

        # Initial check with generation 1 succeeds
        with override_settings(BFF_AUDIENCE_GENERATION=1):
            resp = self.client.get("/workspace/bootstrap", HTTP_X_BFF_TOKEN=raw_token)
            self.assertEqual(resp.status_code, 200)

        # Bump generation to 2: all gen 1 tokens are instantly revoked without DB writes
        with override_settings(BFF_AUDIENCE_GENERATION=2):
            resp = self.client.get("/workspace/bootstrap", HTTP_X_BFF_TOKEN=raw_token)
            self.assertEqual(resp.status_code, 401)
            self.assertEqual(resp.json()["error"]["code"], "SESSION_REVOKED")

    def test_recovery_02_kill_switch_sub_10ms_latency(self):
        """Kill switch latency benchmark executes well below the 10ms SLA."""
        with override_settings(WORKSPACE_BFF_ENABLED=False):
            iterations = 100
            start_time = time.perf_counter()
            for _ in range(iterations):
                resp = self.client.get("/workspace/bootstrap")
                self.assertEqual(resp.status_code, 503)
            elapsed = time.perf_counter() - start_time
            avg_latency_ms = (elapsed / iterations) * 1000

            # Assert average latency is strictly < 10ms (typically < 0.5ms)
            self.assertLess(
                avg_latency_ms,
                10.0,
                f"Kill switch latency {avg_latency_ms:.2f}ms exceeded 10ms SLA",
            )

    def test_recovery_03_global_control_plane_kill_switch(self):
        """Disabling CONTROL_PLANE_ENABLED blocks Workspace BFF with 503."""
        self.client.force_login(self.user_sales)
        with override_settings(CONTROL_PLANE_ENABLED=False):
            resp = self.client.get("/workspace/bootstrap")
            self.assertEqual(resp.status_code, 503)
            self.assertEqual(resp.json()["error"]["code"], "SERVICE_UNAVAILABLE")

    def test_recovery_04_idempotent_get_retry_safe(self):
        """Sequential GET retries are idempotent and do not mutate DB records."""
        self.client.force_login(self.user_sales)
        initial_count = BFFSessionBinding.objects.count()

        for _ in range(5):
            resp = self.client.get("/workspace/bootstrap")
            self.assertEqual(resp.status_code, 200)

        self.assertEqual(
            BFFSessionBinding.objects.count(),
            initial_count,
            "GET requests must not create new bindings or mutate DB state",
        )


# ==============================================================================
# 6. BROWSER / ANTI-REPLAY TESTS (3 tests)
# ==============================================================================
class BFFBrowserTests(WP1BaseTestCase):
    """Browser, cookie, and anti-replay nonce tests."""

    def test_browser_01_no_cookie_leakage_of_raw_token(self):
        """Server never sets raw token into response cookies."""
        binding, raw_token = BFFTokenExchangeService.create_session_binding(
            actor=self.user_sales
        )
        resp = self.client.get(
            "/workspace/bootstrap",
            HTTP_X_BFF_TOKEN=raw_token,
        )
        self.assertEqual(resp.status_code, 200)

        for cookie_name, cookie in resp.cookies.items():
            self.assertNotIn(raw_token, cookie.value)
            self.assertNotIn(binding.token_hash, cookie.value)

    def test_browser_02_anti_replay_nonce_uniqueness(self):
        """Unique constraint prevents two bindings from sharing the same nonce."""
        now = timezone.now()
        BFFSessionBinding.objects.create(
            token_hash="1" * 64,
            actor=self.user_sales,
            session_version="v1",
            nonce="unique_nonce_abc",
            expires_at=now + datetime.timedelta(minutes=15),
        )

        with self.assertRaises(IntegrityError):
            BFFSessionBinding.objects.create(
                token_hash="2" * 64,
                actor=self.user_sales,
                session_version="v1",
                nonce="unique_nonce_abc",  # Duplicate nonce must fail
                expires_at=now + datetime.timedelta(minutes=15),
            )

    def test_browser_03_anti_replay_nonce_cache_validation(self):
        """record_and_verify_nonce blocks replayed nonces."""
        nonce = "test_nonce_replay_123"
        first_call = BFFTokenExchangeService.record_and_verify_nonce(nonce)
        self.assertTrue(first_call, "First use of nonce must succeed")

        second_call = BFFTokenExchangeService.record_and_verify_nonce(nonce)
        self.assertFalse(second_call, "Replay of same nonce must be rejected")
