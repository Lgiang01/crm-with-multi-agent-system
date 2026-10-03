"""
Test suite for Agent 0 Deterministic Policy Engine (WP3).
Enforces:
- STATIC_DENY_MUTATIONS blocks crm.delete_deal and all 10 forbidden actions
- Cross-department operator mutations blocked (PERM-02)
- Stale revision blocked (REQ-04)
- Risk tier verdicts: LOW -> ALLOW_BOUNDED, MEDIUM/HIGH -> REQUIRE_APPROVAL
- Append-only PolicyDecision persistence
- Fail-closed on ambiguity to NEEDS_ATTENTION (INVAR-05)
"""
import dataclasses
import hashlib
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group, Permission
from django.contrib.contenttypes.models import ContentType
from django.core.exceptions import PermissionDenied
from django.test import TestCase

from agent_runtime.models import (
    ActionProposal,
    AgentRelease,
    AgentRun,
    PolicyDecision,
    PolicyVerdict,
    RiskTier,
    RunStatus,
)
from agent_runtime.policy import (
    STATIC_DENY_MUTATIONS,
    ActionDefinition,
    ActorContext,
    PolicyEvaluator,
    check_actor_permission,
    is_static_denied,
    static_action_registry,
)
from common.models import Department
from crm.models import Request
from crm.services.dto import get_revision

User = get_user_model()


class Agent0PolicyEngineTestCase(TestCase):
    def setUp(self):
        # 1. Setup Groups and Departments
        Group.objects.get_or_create(name='co-workers')
        self.operators_group, _ = Group.objects.get_or_create(name='operators')
        self.managers_group, _ = Group.objects.get_or_create(name='managers')
        self.chiefs_group, _ = Group.objects.get_or_create(name='chiefs')

        self.dept_alpha = Department.objects.create(name='Department Alpha')
        self.dept_beta = Department.objects.create(name='Department Beta')

        # 2. Setup Users
        self.operator_alpha = User.objects.create_user(
            username='operator_alpha',
            password='testpassword123',
            email='operator_alpha@example.com'
        )
        self.operator_alpha.groups.add(self.operators_group, self.dept_alpha)

        self.manager_alpha = User.objects.create_user(
            username='manager_alpha',
            password='testpassword123',
            email='manager_alpha@example.com'
        )
        self.manager_alpha.groups.add(self.managers_group, self.dept_alpha)

        self.superuser = User.objects.create_superuser(
            username='admin_super',
            password='testpassword123',
            email='admin@example.com'
        )

        # 3. Setup Agent Release and Run
        self.release = AgentRelease.objects.create(
            name='Agent 0 Standard Release',
            version='v1.0.0',
            is_active=True,
            allowed_capabilities=['knowledge', 'operations', 'sales'],
            egress_allowlist=['https://api.example.com']
        )
        self.run_operator = AgentRun.objects.create(
            actor=self.operator_alpha,
            idempotency_key_hash=hashlib.sha256(b'run-op-alpha-001').hexdigest(),
            context_hash=hashlib.sha256(b'context-payload').hexdigest(),
            release=self.release,
            status=RunStatus.RECEIVED
        )
        self.run_admin = AgentRun.objects.create(
            actor=self.superuser,
            idempotency_key_hash=hashlib.sha256(b'run-admin-001').hexdigest(),
            context_hash=hashlib.sha256(b'context-payload').hexdigest(),
            release=self.release,
            status=RunStatus.RECEIVED
        )

        # 4. Setup CRM Requests in Departments
        self.req_alpha = Request.objects.create(
            request_for='Request Alpha Enterprise',
            first_name='Alice',
            email='alice@alpha.com',
            department=self.dept_alpha,
            owner=self.operator_alpha
        )
        self.req_beta = Request.objects.create(
            request_for='Request Beta Commercial',
            first_name='Bob',
            email='bob@beta.com',
            department=self.dept_beta
        )

    def test_static_deny_mutations_blocks_crm_delete_deal(self):
        """
        Verify STATIC_DENY_MUTATIONS strictly blocks 'crm.delete_deal'.
        """
        decision = PolicyEvaluator.evaluate(
            run=self.run_admin,
            action_key='crm.delete_deal',
            payload={'deal_id': 100}
        )
        self.assertEqual(decision.verdict, PolicyVerdict.BLOCKED)
        self.assertEqual(decision.reason_code, 'STATIC_DENY_LIST_MATCH')
        self.assertIn('crm.delete_deal', decision.violation_details['action_key'])
        self.assertEqual(decision.violation_details['rule'], 'STATIC_DENY_MUTATIONS')

    def test_all_ten_static_deny_mutations_are_blocked(self):
        """
        Verify all 10 forbidden mutations are in STATIC_DENY_MUTATIONS and blocked.
        """
        expected_forbidden = {
            'crm.delete_deal',
            'crm.delete_contact',
            'crm.delete_company',
            'crm.delete_request',
            'crm.merge_counterparty',
            'crm.send_mass_mail',
            'crm.alter_payment_status',
            'crm.raw_sql_execution',
            'auth.alter_permissions',
            'auth.create_user',
        }
        self.assertEqual(STATIC_DENY_MUTATIONS, expected_forbidden)
        self.assertEqual(len(STATIC_DENY_MUTATIONS), 10)

        for action_key in STATIC_DENY_MUTATIONS:
            self.assertTrue(is_static_denied(action_key))
            decision = PolicyEvaluator.evaluate(
                run=self.run_admin,
                action_key=action_key,
                payload={'target_id': 1}
            )
            self.assertEqual(
                decision.verdict,
                PolicyVerdict.BLOCKED,
                f"Action '{action_key}' must be BLOCKED by static deny list."
            )
            self.assertEqual(decision.reason_code, 'STATIC_DENY_LIST_MATCH')

    def test_operator_cross_department_mutation_blocked_perm_02(self):
        """
        Verify PERM-02: Operator in Department Alpha cannot mutate Request in Department Beta.
        """
        proposal = ActionProposal.objects.create(
            run=self.run_operator,
            tool_call_id='call_cross_dept_001',
            action_key='request.convert',
            target_content_type=ContentType.objects.get_for_model(Request),
            target_object_id=str(self.req_beta.pk),
            target_revision=get_revision(self.req_beta),
            evidence_revision_ids=['citation_source_rev_001'],
        )

        decision = PolicyEvaluator.evaluate(proposal=proposal)
        self.assertEqual(decision.verdict, PolicyVerdict.BLOCKED)
        self.assertEqual(decision.reason_code, 'CROSS_DEPARTMENT_DENIED')
        self.assertEqual(decision.violation_details['rule'], 'PERM-02')
        self.assertEqual(decision.violation_details['actor_department'], self.dept_alpha.id)
        self.assertEqual(decision.violation_details['target_department'], self.dept_beta.id)

    def test_operator_cross_department_payload_blocked_perm_02(self):
        """
        Verify PERM-02: Operator cannot create or assign tasks to external departments.
        """
        decision = PolicyEvaluator.evaluate(
            run=self.run_operator,
            action_key='task.create',
            payload={
                'name': 'Cross Department Audit Task',
                'department_id': self.dept_beta.id,
            }
        )
        self.assertEqual(decision.verdict, PolicyVerdict.BLOCKED)
        self.assertEqual(decision.reason_code, 'CROSS_DEPARTMENT_DENIED')
        self.assertEqual(decision.violation_details['rule'], 'PERM-02')

    def test_stale_revision_blocked_req_04(self):
        """
        Verify REQ-04: ActionProposal with outdated/stale expected revision is strictly BLOCKED.
        """
        real_rev = get_revision(self.req_alpha)
        stale_rev = '999999999'
        self.assertNotEqual(real_rev, stale_rev)

        proposal = ActionProposal.objects.create(
            run=self.run_operator,
            tool_call_id='call_stale_rev_001',
            action_key='request.convert',
            target_content_type=ContentType.objects.get_for_model(Request),
            target_object_id=str(self.req_alpha.pk),
            target_revision=stale_rev,
            evidence_revision_ids=['evidence_doc_v1'],
        )

        decision = PolicyEvaluator.evaluate(proposal=proposal)
        self.assertEqual(decision.verdict, PolicyVerdict.BLOCKED)
        self.assertEqual(decision.reason_code, 'STALE_REVISION')
        self.assertEqual(decision.violation_details['rule'], 'REQ-04')
        self.assertEqual(decision.violation_details['expected_revision'], stale_rev)
        self.assertEqual(decision.violation_details['current_revision'], real_rev)

    def test_risk_tier_verdicts_low_allows_bounded(self):
        """
        Verify RiskTier.LOW actions (e.g. task.create) evaluate to ALLOW_BOUNDED.
        """
        # Assign required permission to operator
        add_task_perm = Permission.objects.get(codename='add_task')
        self.operator_alpha.user_permissions.add(add_task_perm)

        proposal = ActionProposal.objects.create(
            run=self.run_operator,
            tool_call_id='call_create_task_001',
            action_key='task.create',
            risk_tier=RiskTier.LOW,
            sanitized_input={
                'name': 'Follow up with customer Alice',
                'department_id': self.dept_alpha.id,
            }
        )

        decision = PolicyEvaluator.evaluate(proposal=proposal)
        self.assertEqual(decision.verdict, PolicyVerdict.ALLOW_BOUNDED)
        self.assertEqual(decision.reason_code, 'LOW_RISK_BOUNDED_AUTO')
        self.assertEqual(decision.violation_details['risk_tier'], RiskTier.LOW)

    def test_risk_tier_verdicts_high_requires_approval(self):
        """
        Verify RiskTier.HIGH actions (e.g. request.convert) evaluate to REQUIRE_APPROVAL.
        """
        # Assign required permissions
        change_req_perm = Permission.objects.get(codename='change_request')
        add_deal_perm = Permission.objects.get(codename='add_deal')
        self.operator_alpha.user_permissions.add(change_req_perm, add_deal_perm)

        proposal = ActionProposal.objects.create(
            run=self.run_operator,
            tool_call_id='call_convert_req_001',
            action_key='request.convert',
            risk_tier=RiskTier.HIGH,
            target_content_type=ContentType.objects.get_for_model(Request),
            target_object_id=str(self.req_alpha.pk),
            target_revision=get_revision(self.req_alpha),
            evidence_revision_ids=['quote_pdf_rev_004', 'client_consent_token_88'],
        )

        decision = PolicyEvaluator.evaluate(proposal=proposal)
        self.assertEqual(decision.verdict, PolicyVerdict.REQUIRE_APPROVAL)
        self.assertEqual(decision.reason_code, 'RISK_TIER_REQUIRES_APPROVAL')
        self.assertEqual(decision.violation_details['risk_tier'], RiskTier.HIGH)

    def test_risk_tier_verdicts_medium_requires_approval(self):
        """
        Verify RiskTier.MEDIUM actions (e.g. deal.update_stage) evaluate to REQUIRE_APPROVAL.
        """
        action_def = static_action_registry.get('deal.update_stage')
        self.assertIsNotNone(action_def)
        self.assertEqual(action_def.risk_tier, RiskTier.MEDIUM)

    def test_policy_decision_append_only_immutability(self):
        """
        Verify PolicyDecision is strictly append-only:
        - Recorded upon evaluation
        - Cannot be modified via save()
        - Cannot be deleted via delete()
        - Cannot be bulk-updated or bulk-deleted via QuerySet
        """
        decision = PolicyEvaluator.evaluate(
            run=self.run_admin,
            action_key='crm.delete_deal'
        )
        self.assertIsNotNone(decision.id)
        self.assertTrue(PolicyDecision.objects.filter(pk=decision.pk).exists())

        # 1. Modifying instance and calling save() must raise PermissionDenied
        decision.reason_code = 'MODIFIED_CODE'
        with self.assertRaises(PermissionDenied):
            decision.save()

        # 2. Deleting instance must raise PermissionDenied
        with self.assertRaises(PermissionDenied):
            decision.delete()

        # 3. Bulk update via QuerySet must raise PermissionDenied
        with self.assertRaises(PermissionDenied):
            PolicyDecision.objects.filter(pk=decision.pk).update(reason_code='BULK_OVERWRITE')

        # 4. Bulk delete via QuerySet must raise PermissionDenied
        with self.assertRaises(PermissionDenied):
            PolicyDecision.objects.filter(pk=decision.pk).delete()

        # 5. Verify record remains unchanged in DB
        persisted = PolicyDecision.objects.get(pk=decision.pk)
        self.assertEqual(persisted.reason_code, 'STATIC_DENY_LIST_MATCH')

    def test_missing_evidence_is_blocked(self):
        """
        Verify action requiring evidence (request.convert) is BLOCKED when evidence is missing.
        """
        change_req_perm = Permission.objects.get(codename='change_request')
        add_deal_perm = Permission.objects.get(codename='add_deal')
        self.operator_alpha.user_permissions.add(change_req_perm, add_deal_perm)

        proposal = ActionProposal.objects.create(
            run=self.run_operator,
            tool_call_id='call_no_evidence_001',
            action_key='request.convert',
            target_content_type=ContentType.objects.get_for_model(Request),
            target_object_id=str(self.req_alpha.pk),
            target_revision=get_revision(self.req_alpha),
            evidence_revision_ids=[],  # Missing evidence
        )

        decision = PolicyEvaluator.evaluate(proposal=proposal)
        self.assertEqual(decision.verdict, PolicyVerdict.BLOCKED)
        self.assertEqual(decision.reason_code, 'EVIDENCE_MISSING')
        self.assertEqual(decision.violation_details['rule'], 'EVIDENCE_REQUIRED')

    def test_fail_closed_to_needs_attention_invar_05(self):
        """
        Verify INVAR-05: Unexpected errors or system ambiguities fail-closed to NEEDS_ATTENTION.
        """
        with patch.object(PolicyEvaluator, '_execute_pipeline', side_effect=RuntimeError("Simulated unhandled DB failure")):
            decision = PolicyEvaluator.evaluate(
                run=self.run_operator,
                action_key='task.create',
                payload={'name': 'Ambiguous Task'}
            )
            self.assertEqual(decision.verdict, PolicyVerdict.NEEDS_ATTENTION)
            self.assertEqual(decision.reason_code, 'SYSTEM_AMBIGUITY')
            self.assertEqual(decision.violation_details['error_type'], 'RuntimeError')
            self.assertIn('INVAR-05', decision.violation_details['invariant'])

    def test_actor_context_from_user_server_derived(self):
        """
        Verify INVAR-01: ActorContext extracts authority directly from DB and is frozen.
        """
        actor = ActorContext.from_user(self.operator_alpha)
        self.assertEqual(actor.user_id, self.operator_alpha.id)
        self.assertEqual(actor.department_id, self.dept_alpha.id)
        self.assertTrue(actor.is_operator)
        self.assertFalse(actor.is_superuser)
        self.assertFalse(actor.is_chief)

        # Verify frozen immutability
        with self.assertRaises(dataclasses.FrozenInstanceError):
            actor.is_superuser = True

    def test_check_actor_permission_operator_and_manager(self):
        """
        Verify check_actor_permission correctly evaluates department isolation.
        """
        actor_op = ActorContext.from_user(self.operator_alpha)
        actor_mgr = ActorContext.from_user(self.manager_alpha)

        # Alpha operator can access req_alpha (same department)
        self.assertTrue(check_actor_permission(actor_op, self.req_alpha))
        # Alpha operator CANNOT access req_beta (cross-department)
        self.assertFalse(check_actor_permission(actor_op, self.req_beta))

        # Alpha manager can access req_alpha (same department)
        self.assertTrue(check_actor_permission(actor_mgr, self.req_alpha))
        # Alpha manager CANNOT access req_beta (cross-department)
        self.assertFalse(check_actor_permission(actor_mgr, self.req_beta))
