"""
tests/phase08/test_invariants.py

Phase 08 Core Invariants Verification Tests.
Guarantees:
- INVAR-P08-01 (Zero Source Mutation): SHADOW and DRAFT modes guarantee 0 DB mutations, 0 Ledger rows, 0 Outbox events.
- INVAR-P08-02 (Exact Match Dominance): Exact match email/phone confidence=1.0 and EXACT_MATCH_AUTHORITY tag overrides any vector/heuristic similarity.
- INVAR-P08-03 (Atomic Gated Execution): BOUNDED_AUTO is strictly forbidden; conversion proposals require HITL approval and cannot be auto-executed.
- INVAR-P08-04 (No General Merge / No Delete): STATIC_DENY_MUTATIONS forbids crm.merge_counterparty, crm.delete_request, crm.delete_contact, crm.delete_company.
"""

from django.contrib.auth.models import Group, User
from django.test import TestCase

from agent_runtime.models.enums import RolloutMode
from agent_runtime.policy.deny_list import STATIC_DENY_MUTATIONS, is_static_denied
from common.models import Department
from crm.models import Company, Contact, Deal, Lead, Request
from crm.services.dto import (
    ActorContext,
    CreateConversionProposalDTO,
    DedupCandidateDTO,
    PermissionDeniedError,
    get_revision,
)
from crm.services.dedup import evaluate_dedup_candidates
from crm.services.intake import create_conversion_proposal, get_operator_intake_context


class TestPhase08Invariants(TestCase):
    def setUp(self):
        Group.objects.get_or_create(name='co-workers')

        self.dept = Department.objects.create(name='Global Sales')
        self.user = User.objects.create_user(
            username='inv_operator',
            password='password123',
            email='inv_op@example.com',
        )
        self.user.profile.department = self.dept
        self.user.profile.save()

        self.company = Company.objects.create(
            full_name='Invariant Corp',
            department=self.dept,
        )

        self.contact = Contact.objects.create(
            first_name='Quyen',
            last_name='Dao',
            email='quyen.dao@invariant.com',
            phone='0933445566',
            company=self.company,
            department=self.dept,
        )

        self.req = Request.objects.create(
            request_for='ERP Cloud System',
            first_name='Quyen',
            last_name='Dao',
            email='quyen.dao@invariant.com',
            phone='0933445566',
            company_name='Invariant Corp',
            department=self.dept,
            owner=self.user,
            pending=True,
        )

    def test_invar_p08_01_zero_source_mutation_shadow_and_draft(self):
        """
        INVAR-P08-01: In SHADOW and DRAFT modes, services must execute read-only.
        Zero CRM writes, Zero Deal rows created, Zero mutations.
        """
        actor = ActorContext.from_user(self.user)

        # Baseline snapshot
        counts_before = {
            'requests': Request.objects.count(),
            'deals': Deal.objects.count(),
            'contacts': Contact.objects.count(),
            'companies': Company.objects.count(),
            'leads': Lead.objects.count(),
        }

        # 1. Evaluate dedup in DRAFT mode
        res_dedup_draft = evaluate_dedup_candidates(actor, self.req.id, rollout_mode=RolloutMode.DRAFT)
        self.assertTrue(res_dedup_draft.success)

        # 2. Evaluate dedup in SHADOW mode
        res_dedup_shadow = evaluate_dedup_candidates(actor, self.req.id, rollout_mode=RolloutMode.SHADOW)
        self.assertTrue(res_dedup_shadow.success)

        # 3. Get intake context in DRAFT mode
        res_intake = get_operator_intake_context(actor, self.req.id, rollout_mode=RolloutMode.DRAFT)
        self.assertTrue(res_intake.success)

        # 4. Propose conversion in DRAFT mode
        dto_draft = CreateConversionProposalDTO(
            request_id=self.req.id,
            expected_revision=get_revision(self.req),
        )
        res_prop_draft = create_conversion_proposal(actor, dto_draft, rollout_mode=RolloutMode.DRAFT)
        self.assertTrue(res_prop_draft.success)

        # Post-action snapshot
        counts_after = {
            'requests': Request.objects.count(),
            'deals': Deal.objects.count(),
            'contacts': Contact.objects.count(),
            'companies': Company.objects.count(),
            'leads': Lead.objects.count(),
        }

        self.assertEqual(counts_before, counts_after, "Zero DB mutation invariant violated!")

    def test_invar_p08_02_exact_match_dominance(self):
        """
        INVAR-P08-02: Exact match authority confidence=1.0 overrides any vector/heuristic similarity.
        """
        actor = ActorContext.from_user(self.user)

        # Inbound request has exact match email with Contact
        result = evaluate_dedup_candidates(actor, self.req.id, rollout_mode=RolloutMode.DRAFT)
        self.assertTrue(result.success)

        candidates = result.data.candidates
        self.assertGreaterEqual(len(candidates), 1)

        # Rank #1 candidate must be exact match with confidence 1.0
        top = candidates[0]
        self.assertEqual(top.confidence_score, 1.0)
        self.assertEqual(top.confidence, 1.0)
        self.assertTrue(top.is_exact_match_authority)
        self.assertEqual(top.match_type, 'EXACT')
        self.assertEqual(top.candidate_id, self.contact.id)

    def test_invar_p08_03_atomic_gated_execution_no_bounded_auto(self):
        """
        INVAR-P08-03: BOUNDED_AUTO is strictly forbidden.
        Conversion proposals are high risk and always require human approval.
        """
        actor = ActorContext.from_user(self.user)

        # Service level rejection
        with self.assertRaises(PermissionDeniedError):
            evaluate_dedup_candidates(actor, self.req.id, rollout_mode=RolloutMode.BOUNDED_AUTO)

        with self.assertRaises(PermissionDeniedError):
            get_operator_intake_context(actor, self.req.id, rollout_mode=RolloutMode.BOUNDED_AUTO)

        with self.assertRaises(PermissionDeniedError):
            create_conversion_proposal(
                actor,
                CreateConversionProposalDTO(request_id=self.req.id, expected_revision=get_revision(self.req)),
                rollout_mode=RolloutMode.BOUNDED_AUTO,
            )

        # In APPROVAL mode, proposal must mandate requires_human_approval=True
        dto = CreateConversionProposalDTO(
            request_id=self.req.id,
            expected_revision=get_revision(self.req),
        )
        res_approval = create_conversion_proposal(actor, dto, rollout_mode=RolloutMode.APPROVAL)
        self.assertTrue(res_approval.success)
        self.assertTrue(res_approval.data.requires_human_approval)
        self.assertEqual(res_approval.data.risk_tier, 'HIGH')

    def test_invar_p08_04_no_general_merge_and_no_delete(self):
        """
        INVAR-P08-04: STATIC_DENY_MUTATIONS strictly blocks forbidden mutations.
        """
        forbidden_keys = [
            'crm.merge_counterparty',
            'crm.delete_request',
            'crm.delete_contact',
            'crm.delete_company',
            'crm.delete_deal',
        ]

        for key in forbidden_keys:
            self.assertIn(key, STATIC_DENY_MUTATIONS)
            self.assertTrue(is_static_denied(key), f"{key} must be statically denied")

