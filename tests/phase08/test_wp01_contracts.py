"""
tests/phase08/test_wp01_contracts.py

Phase 08 WP0 & WP1 Contracts and DTO Tests.
Validates:
- DedupCandidateDTO, DedupProposalDTO, CreateConversionProposalDTO, ConversionProposalDTO, OperatorIntakeContextDTO.
- RolloutMode Enum (SHADOW, DRAFT, APPROVAL, BOUNDED_AUTO).
- Exact match authority invariant (INVAR-P08-02): match_type='EXACT' forces confidence=1.0 and is_exact_match_authority=True.
- BOUNDED_AUTO denial at service boundary.
"""

import pytest
from django.test import TestCase

from agent_runtime.models.enums import RolloutMode
from crm.services.dto import (
    ActorContext,
    ConversionProposalDTO,
    CreateConversionProposalDTO,
    DedupCandidateDTO,
    DedupProposalDTO,
    OperatorIntakeContextDTO,
    PermissionDeniedError,
)
from crm.services.dedup import evaluate_dedup_candidates
from crm.services.intake import create_conversion_proposal, get_operator_intake_context


class TestPhase08ContractsAndDTOs(TestCase):
    def test_rollout_mode_enum(self):
        """RolloutMode must define SHADOW, DRAFT, APPROVAL, and BOUNDED_AUTO."""
        self.assertEqual(RolloutMode.SHADOW, 'SHADOW')
        self.assertEqual(RolloutMode.DRAFT, 'DRAFT')
        self.assertEqual(RolloutMode.APPROVAL, 'APPROVAL')
        self.assertEqual(RolloutMode.BOUNDED_AUTO, 'BOUNDED_AUTO')

    def test_dedup_candidate_dto_exact_match_dominance(self):
        """INVAR-P08-02: Exact match automatically assigns confidence=1.0 and authority tag."""
        candidate = DedupCandidateDTO(
            candidate_id=101,
            entity_type='Contact',
            confidence_score=0.75,  # initial lower score
            match_type='EXACT',
            matched_fields=['email'],
            name='Nguyen Van A',
            email='vana@example.com',
        )
        self.assertEqual(candidate.confidence_score, 1.0)
        self.assertTrue(candidate.is_exact_match_authority)
        self.assertEqual(candidate.confidence, 1.0)
        self.assertEqual(candidate.candidate_type, 'Contact')
        self.assertEqual(candidate.match_source, 'EXACT')
        self.assertEqual(candidate.safe_preview['email'], 'vana@example.com')

    def test_dedup_candidate_dto_heuristic(self):
        """Heuristic candidate preserves its calculated confidence and authority=False."""
        candidate = DedupCandidateDTO(
            candidate_id=102,
            entity_type='Lead',
            confidence_score=0.85,
            match_type='HEURISTIC',
            matched_fields=['name', 'company_name'],
            name='Tran Thi B',
        )
        self.assertEqual(candidate.confidence_score, 0.85)
        self.assertFalse(candidate.is_exact_match_authority)

    def test_dedup_proposal_dto_contract(self):
        """DedupProposalDTO structure and serialization."""
        dto = DedupProposalDTO(
            request_id=1,
            rollout_mode='DRAFT',
            candidates=[
                DedupCandidateDTO(
                    candidate_id=101,
                    entity_type='Contact',
                    confidence_score=1.0,
                    match_type='EXACT',
                )
            ],
            evaluation_metadata={'query_time_ms': 12},
        )
        self.assertEqual(dto.request_id, 1)
        self.assertEqual(dto.rollout_mode, 'DRAFT')
        self.assertEqual(len(dto.candidates), 1)
        self.assertEqual(dto.candidates[0].candidate_id, 101)

    def test_create_conversion_proposal_dto(self):
        """CreateConversionProposalDTO contracts."""
        dto = CreateConversionProposalDTO(
            request_id=42,
            expected_revision='2026-10-06T12:00:00.000000Z',
            target_stage_id=5,
            justification='High intent customer',
            idempotency_key='idemp-12345',
        )
        self.assertEqual(dto.request_id, 42)
        self.assertEqual(dto.target_stage_id, 5)
        self.assertEqual(dto.idempotency_key, 'idemp-12345')

    def test_conversion_proposal_dto_contract(self):
        """ConversionProposalDTO enforces HIGH risk and human approval."""
        proposal = ConversionProposalDTO(
            request_id=42,
            action_key='crm.convert_request',
            risk_tier='HIGH',
            proposed_deal={'name': 'Project Alpha'},
            proposed_contact={'name': 'John Doe'},
            evidence_citations=['request:42'],
            requires_human_approval=True,
            rollout_mode='APPROVAL',
        )
        self.assertEqual(proposal.action_key, 'crm.convert_request')
        self.assertEqual(proposal.risk_tier, 'HIGH')
        self.assertTrue(proposal.requires_human_approval)
        self.assertEqual(proposal.rollout_mode, 'APPROVAL')

    def test_operator_intake_context_dto_contract(self):
        """OperatorIntakeContextDTO structure and sanitized content default."""
        intake = OperatorIntakeContextDTO(
            request_id=10,
            ticket='REQ-00010',
            request_for='ERP Consulting',
            receipt_date='2026-10-06T10:00:00Z',
            source_type='WEB',
            pending=True,
            subsequent=False,
            duplicate=False,
            case=False,
            verification_required=False,
            department_id=1,
            department_name='Sales',
            owner_id=2,
            owner_username='sales_rep',
            customer_data={'name': 'Acme Corp', 'email': 'contact@acme.com'},
            product_ids=[1, 2],
            revision='rev-10',
            is_handoff_locked=False,
            rollout_mode='DRAFT',
        )
        self.assertEqual(intake.ticket, 'REQ-00010')
        self.assertEqual(intake.customer_data['name'], 'Acme Corp')
        self.assertEqual(intake.sanitized_content['email'], 'contact@acme.com')

    def test_service_denies_bounded_auto(self):
        """All Phase 08 services must explicitly reject BOUNDED_AUTO."""
        actor = ActorContext(user=None, user_id=1, department_id=None, is_superuser=True)
        
        with self.assertRaises(PermissionDeniedError) as cm1:
            evaluate_dedup_candidates(actor=actor, request_id=1, rollout_mode='BOUNDED_AUTO')
        self.assertIn("BOUNDED_AUTO is explicitly forbidden", str(cm1.exception))

        with self.assertRaises(PermissionDeniedError) as cm2:
            get_operator_intake_context(actor=actor, request_id=1, rollout_mode='BOUNDED_AUTO')
        self.assertIn("BOUNDED_AUTO is explicitly forbidden", str(cm2.exception))

        with self.assertRaises(PermissionDeniedError) as cm3:
            create_conversion_proposal(
                actor=actor,
                dto=CreateConversionProposalDTO(request_id=1, expected_revision='rev'),
                rollout_mode='BOUNDED_AUTO'
            )
        self.assertIn("BOUNDED_AUTO is explicitly forbidden", str(cm3.exception))
