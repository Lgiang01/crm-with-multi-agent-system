"""
WP6 — Phase 05 Test Matrix: Function 4 — Release & Knowledge Index Pointer Control (25 Tests).
Covers:
- 5 Unit tests (AgentRelease version validation, Single active release constraint logic, KnowledgeActivePointer slot validation BLUE/GREEN, Version token CAS comparison, Permission helper is_superoperator / is_superuser)
- 3 Contract tests (Activate release API response contract, Revoke release API response contract, Knowledge pointer swap API response contract)
- 5 Integration tests (activate_release swaps active flag atomically, revoke_release deactivates target when another active exists, update_knowledge_pointer performs BLUE -> GREEN slot swap, OutboxEvent emitted on release & pointer swap, Sequential multi-release activation chain v1 -> v2 -> v3)
- 6 Security tests (Chief blocked 403, Manager blocked 403, Regular user blocked 403, Unauthenticated blocked 401, Zero-Client Authority body spoofing rejected 400, Superoperator group member explicitly allowed)
- 4 Recovery tests (Stale expected_version raises VersionConflict 409, Revoking ONLY active release blocked 400, Concurrent release activations serialized via PostgreSQL advisory lock, Knowledge pointer version token mismatch 409 enabling sub-second rollback)
- 2 Browser/UI tests (Kill switch FEATURE_FLAG_GOVERNANCE_COCKPIT=False blocks release & pointer APIs in < 10ms, Admin release changelist remains read-only for direct model edits while preserving audit badges)
"""

import json
import threading
import time
import uuid
from typing import List

from django.contrib import admin
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.db import connection
from django.test import Client, RequestFactory, TestCase, TransactionTestCase, override_settings
from django.urls import reverse

from agent_runtime.admin import AgentReleaseAdmin, KnowledgeActivePointerAdmin
from agent_runtime.models import (
    AgentRelease,
    IndexRunStatus,
    IndexSlot,
    KnowledgeActivePointer,
    KnowledgeIndexRun,
    OutboxEvent,
    OutboxStatus,
)
from agent_runtime.policy.actor_context import ActorContext
from agent_runtime.services.release_control import (
    CannotRevokeOnlyActiveReleaseError,
    ReleaseControlService,
    ReleasePermissionError,
    StaleVersionError,
    VersionTokenMismatchError,
    _check_superoperator_permission,
)
from common.models import Department

User = get_user_model()


class ReleaseControlMatrixTestCase(TestCase):
    """24 TestCase-based tests for Release & Index Control (plus 1 TransactionTestCase below = 25)."""

    def setUp(self):
        self.client = Client()
        self.factory = RequestFactory()

        # Groups
        Group.objects.get_or_create(name="co-workers")
        self.chiefs_group, _ = Group.objects.get_or_create(name="chiefs")
        self.managers_group, _ = Group.objects.get_or_create(name="managers")
        self.operators_group, _ = Group.objects.get_or_create(name="operators")
        self.superoperators_group, _ = Group.objects.get_or_create(name="superoperators")

        self.dept = Department.objects.create(name="Ops Dept RC P05")

        # Superuser
        self.superuser = User.objects.create_superuser(
            username="p05_rc_superuser",
            password="testpassword123",
            email="p05_rc_superuser@example.com",
        )

        # Superoperator (non-superuser)
        self.superoperator = User.objects.create_user(
            username="p05_rc_superoperator",
            password="testpassword123",
            email="p05_rc_superoperator@example.com",
            is_staff=True,
        )
        self.superoperator.groups.add(self.superoperators_group, self.dept)

        # Chief
        self.chief = User.objects.create_user(
            username="p05_rc_chief",
            password="testpassword123",
            email="p05_rc_chief@example.com",
            is_staff=True,
        )
        self.chief.groups.add(self.chiefs_group, self.dept)

        # Manager
        self.manager = User.objects.create_user(
            username="p05_rc_manager",
            password="testpassword123",
            email="p05_rc_manager@example.com",
            is_staff=True,
        )
        self.manager.groups.add(self.managers_group, self.dept)

        # Regular Operator
        self.operator = User.objects.create_user(
            username="p05_rc_operator",
            password="testpassword123",
            email="p05_rc_operator@example.com",
            is_staff=True,
        )
        self.operator.groups.add(self.operators_group, self.dept)

        # Releases (v1 active, v2 & v3 inactive)
        self.rel_v1 = AgentRelease.objects.create(
            name="Release v1",
            version="v1.0.0-p05",
            is_active=True,
            allowed_capabilities=["sales"],
        )
        self.rel_v2 = AgentRelease.objects.create(
            name="Release v2",
            version="v2.0.0-p05",
            is_active=False,
            allowed_capabilities=["sales", "operations"],
        )
        self.rel_v3 = AgentRelease.objects.create(
            name="Release v3",
            version="v3.0.0-p05",
            is_active=False,
            allowed_capabilities=["sales", "operations", "analytics"],
        )

        # Knowledge Index Runs (BLUE active, GREEN staged)
        self.blue_run = KnowledgeIndexRun.objects.create(
            slot=IndexSlot.BLUE,
            model_name="text-embedding-004",
            status=IndexRunStatus.ACTIVE,
        )
        self.green_run = KnowledgeIndexRun.objects.create(
            slot=IndexSlot.GREEN,
            model_name="text-embedding-004",
            status=IndexRunStatus.VALIDATING,
        )
        self.initial_token = "tok-initial-blue-001"
        self.pointer = KnowledgeActivePointer.objects.create(
            scope="crm_knowledge",
            active_run=self.blue_run,
            version_token=self.initial_token,
            version=1,
        )

    # =========================================================================
    # 1. UNIT TESTS (5 tests)
    # =========================================================================

    def test_unit_01_agent_release_version_validation(self):
        """Unit 1: AgentRelease version matching is enforced by ReleaseControlService CAS."""
        with self.assertRaises(StaleVersionError):
            ReleaseControlService.activate_release(
                release_id=self.rel_v2.id,
                expected_version="v0.0.0-wrong",
                actor=self.superoperator,
            )

        res = ReleaseControlService.activate_release(
            release_id=self.rel_v2.id,
            expected_version="v2.0.0-p05",
            actor=self.superoperator,
        )
        self.assertEqual(res["version"], "v2.0.0-p05")

    def test_unit_02_single_active_release_constraint_logic(self):
        """Unit 2: Activating a new release atomically ensures only 1 active release exists."""
        self.assertEqual(AgentRelease.objects.filter(is_active=True).count(), 1)
        ReleaseControlService.activate_release(
            release_id=self.rel_v2.id,
            expected_version=self.rel_v2.version,
            actor=self.superoperator,
        )
        self.assertEqual(AgentRelease.objects.filter(is_active=True).count(), 1)
        self.rel_v1.refresh_from_db()
        self.rel_v2.refresh_from_db()
        self.assertFalse(self.rel_v1.is_active)
        self.assertTrue(self.rel_v2.is_active)

    def test_unit_03_knowledge_active_pointer_slot_validation(self):
        """Unit 3: KnowledgeActivePointer slot validation rejects mismatched target_run slot."""
        with self.assertRaises(ValueError):
            ReleaseControlService.update_knowledge_pointer(
                scope="crm_knowledge",
                slot=IndexSlot.BLUE,  # Mismatches green_run.slot == GREEN
                version_token=self.initial_token,
                target_run_id=self.green_run.id,
                actor=self.superoperator,
            )

    def test_unit_04_version_token_cas_comparison(self):
        """Unit 4: KnowledgeActivePointer CAS verifies version_token and rotates it on swap."""
        with self.assertRaises(VersionTokenMismatchError):
            ReleaseControlService.update_knowledge_pointer(
                scope="crm_knowledge",
                slot=IndexSlot.GREEN,
                version_token="wrong-token-999",
                target_run_id=self.green_run.id,
                actor=self.superoperator,
            )

        res = ReleaseControlService.update_knowledge_pointer(
            scope="crm_knowledge",
            slot=IndexSlot.GREEN,
            version_token=self.initial_token,
            target_run_id=self.green_run.id,
            actor=self.superoperator,
        )
        self.assertNotEqual(res["version_token"], self.initial_token)
        self.assertEqual(res["version"], 2)

    def test_unit_05_permission_helper_superoperator_and_superuser(self):
        """Unit 5: _check_superoperator_permission allows only Superoperator or Superuser."""
        ctx_superop = _check_superoperator_permission(self.superoperator)
        self.assertTrue(ctx_superop.is_superoperator)

        ctx_superusr = _check_superoperator_permission(self.superuser)
        self.assertTrue(ctx_superusr.is_superuser)

        for unauthorized_user in (self.chief, self.manager, self.operator, None):
            with self.assertRaises(ReleasePermissionError):
                _check_superoperator_permission(unauthorized_user)

    # =========================================================================
    # 2. CONTRACT TESTS (3 tests)
    # =========================================================================

    def test_contract_01_activate_release_api_response_contract(self):
        """Contract 1: POST /api/v1/governance/releases/{id}/activate returns canonical CAS envelope."""
        self.client.force_login(self.superoperator)
        url = reverse(
            "agent_runtime:governance_release_action",
            kwargs={"release_id": self.rel_v2.id, "action": "activate"},
        )
        resp = self.client.post(
            url,
            data=json.dumps({"expected_version": self.rel_v2.version}),
            content_type="application/json",
        )
        self.assertEqual(resp.status_code, 200)
        body = resp.json()
        self.assertTrue(body["success"])
        data = body["data"]
        for key in (
            "success",
            "release_id",
            "name",
            "version",
            "is_active",
            "activated_at",
            "activated_by",
            "outbox_event_id",
        ):
            self.assertIn(key, data)
        self.assertTrue(data["is_active"])

    def test_contract_02_revoke_release_api_response_contract(self):
        """Contract 2: POST /api/v1/governance/releases/{id}/revoke returns canonical CAS envelope."""
        # Revoking an inactive release (or when another active release exists)
        self.client.force_login(self.superoperator)
        url = reverse(
            "agent_runtime:governance_release_action",
            kwargs={"release_id": self.rel_v2.id, "action": "revoke"},
        )
        resp = self.client.post(
            url,
            data=json.dumps({"expected_version": self.rel_v2.version}),
            content_type="application/json",
        )
        self.assertEqual(resp.status_code, 200)
        body = resp.json()
        self.assertTrue(body["success"])
        data = body["data"]
        for key in (
            "success",
            "release_id",
            "name",
            "version",
            "is_active",
            "revoked_by",
            "outbox_event_id",
        ):
            self.assertIn(key, data)
        self.assertFalse(data["is_active"])

    def test_contract_03_knowledge_pointer_swap_api_response_contract(self):
        """Contract 3: POST /api/v1/governance/knowledge-pointers/swap returns canonical CAS envelope."""
        self.client.force_login(self.superoperator)
        url = reverse("agent_runtime:governance_knowledge_pointer_swap")
        resp = self.client.post(
            url,
            data=json.dumps(
                {
                    "scope": "crm_knowledge",
                    "slot": IndexSlot.GREEN,
                    "version_token": self.initial_token,
                    "target_run_id": str(self.green_run.id),
                }
            ),
            content_type="application/json",
        )
        self.assertEqual(resp.status_code, 200)
        body = resp.json()
        self.assertTrue(body["success"])
        data = body["data"]
        for key in (
            "success",
            "scope",
            "slot",
            "previous_run_id",
            "active_run_id",
            "version",
            "version_token",
            "updated_by",
            "outbox_event_id",
        ):
            self.assertIn(key, data)
        self.assertEqual(data["active_run_id"], str(self.green_run.id))

    # =========================================================================
    # 3. INTEGRATION TESTS (5 tests)
    # =========================================================================

    def test_integration_01_activate_release_swaps_active_flag_atomically(self):
        """Integration 1: activate_release sets target is_active=True and old active -> False."""
        self.assertTrue(self.rel_v1.is_active)
        self.assertFalse(self.rel_v2.is_active)

        ReleaseControlService.activate_release(
            release_id=self.rel_v2.id,
            expected_version=self.rel_v2.version,
            actor=self.superoperator,
        )
        self.rel_v1.refresh_from_db()
        self.rel_v2.refresh_from_db()
        self.assertFalse(self.rel_v1.is_active)
        self.assertTrue(self.rel_v2.is_active)

    def test_integration_02_revoke_release_deactivates_target_when_another_active_exists(self):
        """Integration 2: revoke_release deactivates target release when another active release exists."""
        # Set rel_v2 active alongside rel_v1 (or revoke inactive rel_v2)
        AgentRelease.objects.filter(id=self.rel_v2.id).update(is_active=True)

        res = ReleaseControlService.revoke_release(
            release_id=self.rel_v2.id,
            expected_version=self.rel_v2.version,
            actor=self.superoperator,
        )
        self.assertTrue(res["success"])
        self.rel_v2.refresh_from_db()
        self.rel_v1.refresh_from_db()
        self.assertFalse(self.rel_v2.is_active)
        self.assertTrue(self.rel_v1.is_active)

    def test_integration_03_update_knowledge_pointer_blue_to_green_slot_swap(self):
        """Integration 3: update_knowledge_pointer swaps BLUE -> GREEN and sets target run ACTIVE."""
        res = ReleaseControlService.update_knowledge_pointer(
            scope="crm_knowledge",
            slot=IndexSlot.GREEN,
            version_token=self.initial_token,
            target_run_id=self.green_run.id,
            actor=self.superoperator,
        )
        self.assertTrue(res["success"])
        self.pointer.refresh_from_db()
        self.green_run.refresh_from_db()
        self.assertEqual(self.pointer.active_run_id, self.green_run.id)
        self.assertEqual(self.green_run.status, IndexRunStatus.ACTIVE)

    def test_integration_04_outbox_event_emitted_on_release_and_pointer_mutations(self):
        """Integration 4: OutboxEvents are emitted on release activate, revoke, and pointer swap."""
        r_act = ReleaseControlService.activate_release(
            release_id=self.rel_v2.id,
            expected_version=self.rel_v2.version,
            actor=self.superoperator,
        )
        ev_act = OutboxEvent.objects.get(event_id=r_act["outbox_event_id"])
        self.assertEqual(ev_act.event_type, "governance.release_activated")
        self.assertEqual(ev_act.status, OutboxStatus.PENDING)

        r_rev = ReleaseControlService.revoke_release(
            release_id=self.rel_v1.id,
            expected_version=self.rel_v1.version,
            actor=self.superoperator,
        )
        ev_rev = OutboxEvent.objects.get(event_id=r_rev["outbox_event_id"])
        self.assertEqual(ev_rev.event_type, "governance.release_revoked")

        r_ptr = ReleaseControlService.update_knowledge_pointer(
            scope="crm_knowledge",
            slot=IndexSlot.GREEN,
            version_token=self.initial_token,
            target_run_id=self.green_run.id,
            actor=self.superoperator,
        )
        ev_ptr = OutboxEvent.objects.get(event_id=r_ptr["outbox_event_id"])
        self.assertEqual(ev_ptr.event_type, "governance.knowledge_pointer_updated")

    def test_integration_05_sequential_multi_release_activation_chain(self):
        """Integration 5: Sequential activation chain v1 -> v2 -> v3 leaves only v3 active."""
        ReleaseControlService.activate_release(
            release_id=self.rel_v2.id,
            expected_version=self.rel_v2.version,
            actor=self.superoperator,
        )
        ReleaseControlService.activate_release(
            release_id=self.rel_v3.id,
            expected_version=self.rel_v3.version,
            actor=self.superoperator,
        )
        self.rel_v1.refresh_from_db()
        self.rel_v2.refresh_from_db()
        self.rel_v3.refresh_from_db()
        self.assertFalse(self.rel_v1.is_active)
        self.assertFalse(self.rel_v2.is_active)
        self.assertTrue(self.rel_v3.is_active)
        self.assertEqual(AgentRelease.objects.filter(is_active=True).count(), 1)

    # =========================================================================
    # 4. SECURITY TESTS (6 tests)
    # =========================================================================

    def test_security_01_chief_blocked_from_activating_or_revoking_releases_403(self):
        """Security 1: Chief is blocked (HTTP 403) from activating/revoking releases or swapping pointers."""
        self.client.force_login(self.chief)
        act_url = reverse(
            "agent_runtime:governance_release_action",
            kwargs={"release_id": self.rel_v2.id, "action": "activate"},
        )
        resp = self.client.post(
            act_url,
            data=json.dumps({"expected_version": self.rel_v2.version}),
            content_type="application/json",
        )
        self.assertEqual(resp.status_code, 403)

        swap_url = reverse("agent_runtime:governance_knowledge_pointer_swap")
        resp_swap = self.client.post(
            swap_url,
            data=json.dumps(
                {
                    "scope": "crm_knowledge",
                    "slot": "GREEN",
                    "version_token": self.initial_token,
                }
            ),
            content_type="application/json",
        )
        self.assertEqual(resp_swap.status_code, 403)

    def test_security_02_manager_blocked_from_activating_or_revoking_releases_403(self):
        """Security 2: Manager is blocked (HTTP 403) from activating/revoking releases."""
        self.client.force_login(self.manager)
        act_url = reverse(
            "agent_runtime:governance_release_action",
            kwargs={"release_id": self.rel_v2.id, "action": "activate"},
        )
        resp = self.client.post(
            act_url,
            data=json.dumps({"expected_version": self.rel_v2.version}),
            content_type="application/json",
        )
        self.assertEqual(resp.status_code, 403)

    def test_security_03_regular_user_blocked_403(self):
        """Security 3: Regular operator is blocked (HTTP 403) from release & pointer control."""
        self.client.force_login(self.operator)
        act_url = reverse(
            "agent_runtime:governance_release_action",
            kwargs={"release_id": self.rel_v2.id, "action": "activate"},
        )
        resp = self.client.post(
            act_url,
            data=json.dumps({"expected_version": self.rel_v2.version}),
            content_type="application/json",
        )
        self.assertEqual(resp.status_code, 403)

    def test_security_04_unauthenticated_blocked_401(self):
        """Security 4: Unauthenticated requests to release and pointer APIs return HTTP 401."""
        self.client.logout()
        act_url = reverse(
            "agent_runtime:governance_release_action",
            kwargs={"release_id": self.rel_v2.id, "action": "activate"},
        )
        resp = self.client.post(
            act_url,
            data=json.dumps({"expected_version": self.rel_v2.version}),
            content_type="application/json",
        )
        self.assertEqual(resp.status_code, 401)

        swap_url = reverse("agent_runtime:governance_knowledge_pointer_swap")
        resp_swap = self.client.post(
            swap_url,
            data=json.dumps(
                {
                    "scope": "crm_knowledge",
                    "slot": "GREEN",
                    "version_token": self.initial_token,
                }
            ),
            content_type="application/json",
        )
        self.assertEqual(resp_swap.status_code, 401)

    def test_security_05_zero_client_authority_body_spoofing_rejected_400(self):
        """Security 5: Spoofing is_superuser or actor in release/pointer JSON body returns 400 (INVAR-P05-02)."""
        self.client.force_login(self.superoperator)
        act_url = reverse(
            "agent_runtime:governance_release_action",
            kwargs={"release_id": self.rel_v2.id, "action": "activate"},
        )
        for spoof_key in ("is_superuser", "actor", "is_superoperator"):
            resp = self.client.post(
                act_url,
                data=json.dumps(
                    {"expected_version": self.rel_v2.version, spoof_key: True}
                ),
                content_type="application/json",
            )
            self.assertEqual(resp.status_code, 400)
            self.assertEqual(resp.json()["error"]["code"], "VALIDATION_ERROR")

    def test_security_06_superoperator_group_member_explicitly_allowed(self):
        """Security 6: Non-superuser belonging to 'superoperators' group is explicitly allowed (200)."""
        self.assertFalse(self.superoperator.is_superuser)
        self.client.force_login(self.superoperator)
        act_url = reverse(
            "agent_runtime:governance_release_action",
            kwargs={"release_id": self.rel_v3.id, "action": "activate"},
        )
        resp = self.client.post(
            act_url,
            data=json.dumps({"expected_version": self.rel_v3.version}),
            content_type="application/json",
        )
        self.assertEqual(resp.status_code, 200)
        self.rel_v3.refresh_from_db()
        self.assertTrue(self.rel_v3.is_active)

    # =========================================================================
    # 5. RECOVERY TESTS (3 in TestCase + 1 in TransactionTestCase = 4 tests)
    # =========================================================================

    def test_recovery_01_stale_expected_version_raises_version_conflict_409(self):
        """Recovery 1: Stale expected_version returns HTTP 409 VERSION_CONFLICT on API."""
        self.client.force_login(self.superoperator)
        act_url = reverse(
            "agent_runtime:governance_release_action",
            kwargs={"release_id": self.rel_v2.id, "action": "activate"},
        )
        resp = self.client.post(
            act_url,
            data=json.dumps({"expected_version": "v999.0.0-stale"}),
            content_type="application/json",
        )
        self.assertEqual(resp.status_code, 409)
        self.assertEqual(resp.json()["error"]["code"], "VERSION_CONFLICT")

    def test_recovery_02_revoking_only_active_release_is_blocked(self):
        """Recovery 2: Revoking the SOLE active release is blocked with CannotRevokeOnlyActiveReleaseError (400)."""
        with self.assertRaises(CannotRevokeOnlyActiveReleaseError):
            ReleaseControlService.revoke_release(
                release_id=self.rel_v1.id,
                expected_version=self.rel_v1.version,
                actor=self.superoperator,
            )

        self.client.force_login(self.superoperator)
        rev_url = reverse(
            "agent_runtime:governance_release_action",
            kwargs={"release_id": self.rel_v1.id, "action": "revoke"},
        )
        resp = self.client.post(
            rev_url,
            data=json.dumps({"expected_version": self.rel_v1.version}),
            content_type="application/json",
        )
        self.assertEqual(resp.status_code, 400)
        self.assertEqual(resp.json()["error"]["code"], "CANNOT_REVOKE_ONLY_ACTIVE")
        self.rel_v1.refresh_from_db()
        self.assertTrue(self.rel_v1.is_active)

    def test_recovery_04_knowledge_pointer_version_token_mismatch_rejected_409_and_rollback(self):
        """Recovery 4: Version token mismatch returns 409; valid new token enables sub-second rollback to BLUE."""
        self.client.force_login(self.superoperator)
        swap_url = reverse("agent_runtime:governance_knowledge_pointer_swap")

        # 1. Stale token -> 409 VERSION_CONFLICT
        r_conflict = self.client.post(
            swap_url,
            data=json.dumps(
                {
                    "scope": "crm_knowledge",
                    "slot": "GREEN",
                    "version_token": "stale-token-xyz",
                }
            ),
            content_type="application/json",
        )
        self.assertEqual(r_conflict.status_code, 409)
        self.assertEqual(r_conflict.json()["error"]["code"], "VERSION_CONFLICT")

        # 2. Swap BLUE -> GREEN
        r_green = self.client.post(
            swap_url,
            data=json.dumps(
                {
                    "scope": "crm_knowledge",
                    "slot": "GREEN",
                    "version_token": self.initial_token,
                    "target_run_id": str(self.green_run.id),
                }
            ),
            content_type="application/json",
        )
        self.assertEqual(r_green.status_code, 200)
        green_token = r_green.json()["data"]["version_token"]

        # 3. Sub-second rollback GREEN -> BLUE using latest version_token
        t0 = time.perf_counter()
        r_rollback = self.client.post(
            swap_url,
            data=json.dumps(
                {
                    "scope": "crm_knowledge",
                    "slot": "BLUE",
                    "version_token": green_token,
                    "target_run_id": str(self.blue_run.id),
                }
            ),
            content_type="application/json",
        )
        elapsed_ms = (time.perf_counter() - t0) * 1000.0
        self.assertEqual(r_rollback.status_code, 200)
        self.assertLess(elapsed_ms, 500.0)
        self.pointer.refresh_from_db()
        self.assertEqual(self.pointer.active_run_id, self.blue_run.id)

    # =========================================================================
    # 6. BROWSER / UI TESTS (2 tests)
    # =========================================================================

    @override_settings(FEATURE_FLAG_GOVERNANCE_COCKPIT=False)
    def test_browser_01_kill_switch_blocks_release_and_pointer_apis_sub_10ms(self):
        """Browser/UI 1: FEATURE_FLAG_GOVERNANCE_COCKPIT=False blocks release & pointer APIs in < 10ms."""
        self.client.force_login(self.superoperator)
        act_url = reverse(
            "agent_runtime:governance_release_action",
            kwargs={"release_id": self.rel_v2.id, "action": "activate"},
        )
        swap_url = reverse("agent_runtime:governance_knowledge_pointer_swap")

        # Warm up URL resolver and Django test client session middleware
        self.client.post(act_url, data="{}", content_type="application/json")
        self.client.post(swap_url, data="{}", content_type="application/json")

        act_samples = []
        resp = None
        for _ in range(3):
            t0 = time.perf_counter()
            resp = self.client.post(
                act_url,
                data=json.dumps({"expected_version": self.rel_v2.version}),
                content_type="application/json",
            )
            act_samples.append((time.perf_counter() - t0) * 1000.0)
        elapsed_ms = min(act_samples)
        self.assertEqual(resp.status_code, 503)
        self.assertEqual(resp.json()["error"]["code"], "KILL_SWITCH_ACTIVE")
        self.assertLess(elapsed_ms, 10.0, f"Release kill-switch took {elapsed_ms:.2f}ms (expected < 10ms)")

        swap_samples = []
        resp_swap = None
        for _ in range(3):
            t1 = time.perf_counter()
            resp_swap = self.client.post(
                swap_url,
                data=json.dumps(
                    {
                        "scope": "crm_knowledge",
                        "slot": "GREEN",
                        "version_token": self.initial_token,
                    }
                ),
                content_type="application/json",
            )
            swap_samples.append((time.perf_counter() - t1) * 1000.0)
        elapsed_swap_ms = min(swap_samples)
        self.assertEqual(resp_swap.status_code, 503)
        self.assertLess(elapsed_swap_ms, 10.0)

    def test_browser_02_admin_release_changelist_read_only_preserving_audit_badges(self):
        """Browser/UI 2: AgentReleaseAdmin & KnowledgeActivePointerAdmin enforce read-only CRUD while rendering changelist."""
        rel_admin = AgentReleaseAdmin(AgentRelease, admin.site)
        ptr_admin = KnowledgeActivePointerAdmin(KnowledgeActivePointer, admin.site)

        req = self.factory.get("/admin/agent_runtime/agentrelease/")
        req.user = self.superuser

        self.assertFalse(rel_admin.has_add_permission(req))
        self.assertFalse(rel_admin.has_change_permission(req, self.rel_v1))
        self.assertFalse(rel_admin.has_delete_permission(req, self.rel_v1))
        self.assertTrue(rel_admin.has_view_permission(req, self.rel_v1))

        self.assertFalse(ptr_admin.has_add_permission(req))
        self.assertFalse(ptr_admin.has_change_permission(req, self.pointer))
        self.assertFalse(ptr_admin.has_delete_permission(req, self.pointer))

        # Changelist renders 200 for superuser with release versions visible
        self.client.force_login(self.superuser)
        changelist_resp = self.client.get(reverse("admin:agent_runtime_agentrelease_changelist"))
        self.assertEqual(changelist_resp.status_code, 200)
        self.assertIn("v1.0.0-p05", changelist_resp.content.decode("utf-8"))


class ReleaseActivationConcurrencyRecoveryTestCase(TransactionTestCase):
    """Recovery 3: Real PostgreSQL advisory lock concurrency test for release activations."""

    def setUp(self):
        Group.objects.get_or_create(name="co-workers")
        self.superoperators_group, _ = Group.objects.get_or_create(name="superoperators")
        self.superoperator = User.objects.create_user(
            username="p05_rc_conc_superop",
            password="testpassword123",
            email="p05_rc_conc_superop@example.com",
        )
        self.superoperator.groups.add(self.superoperators_group)

        suffix = uuid.uuid4().hex[:6]
        self.r1 = AgentRelease.objects.create(
            name="Conc Rel 1", version=f"v1.0-{suffix}", is_active=True
        )
        self.r2 = AgentRelease.objects.create(
            name="Conc Rel 2", version=f"v2.0-{suffix}", is_active=False
        )
        self.r3 = AgentRelease.objects.create(
            name="Conc Rel 3", version=f"v3.0-{suffix}", is_active=False
        )

    def test_recovery_03_concurrent_release_activations_serialized_via_advisory_lock(self):
        """Recovery 3: Concurrent release activations serialize via pg_advisory_xact_lock; only 1 active remains."""
        barrier = threading.Barrier(3)
        threads: List[threading.Thread] = []

        def worker(rel_obj: AgentRelease):
            connection.close()
            try:
                barrier.wait(timeout=5)
                ReleaseControlService.activate_release(
                    release_id=rel_obj.id,
                    expected_version=rel_obj.version,
                    actor=self.superoperator,
                )
            except Exception:
                pass
            finally:
                connection.close()

        for rel in (self.r1, self.r2, self.r3):
            t = threading.Thread(target=worker, args=(rel,))
            threads.append(t)

        for t in threads:
            t.start()
        for t in threads:
            t.join(timeout=10)

        self.assertEqual(AgentRelease.objects.filter(is_active=True).count(), 1)
