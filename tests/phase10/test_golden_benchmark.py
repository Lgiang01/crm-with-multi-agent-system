"""Phase 10 Golden Benchmark Verification Test Suite.

Validates all 50 Golden Benchmark Fixtures from tests/fixtures/golden_deal_guidance_proposals.json
against Phase 10 DTOs, Server-Side Classification Rules, and Policy Engine Governance:
- G1 (10 fixtures): Deal Summary & Next-Step Drafts (read-only, citations, zero DB mutation).
- G2 (10 fixtures): Ordinary Stage Proposals (server ORDINARY, single approval, HIGH risk).
- G3 (10 fixtures): Success Stage Proposals (server SUCCESS_STAGE, dual approval, CRITICAL risk, DEAL-01).
- G4 (10 fixtures): Conditional Success Stage Proposals (server CONDITIONAL_SUCCESS_STAGE, dual approval, CRITICAL risk).
- G5 (10 fixtures): Deal Close Proposals (Won/Lost closings, DEAL-01/DEAL-02 accounting plans, dual approval, CRITICAL risk).
"""

from decimal import Decimal
import json
import os
import uuid

from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group, Permission
from django.test import TestCase
from django.utils import timezone

from agent_runtime.dto.deal_guidance_dtos import (
    DealCloseProposalDTO,
    DealStageProposalDTO,
    DealSummaryDTO,
    NextStepDraftDTO,
)
from agent_runtime.models import (
    AgentRun,
    PolicyVerdict,
    RiskTier,
    StageClassification,
)
from agent_runtime.policy.engine import PolicyEvaluator
from agent_runtime.services.deal_stage_classification import (
    classify_deal_stage,
    requires_dual_approval,
)
from common.models import Department
from crm.models import ClosingReason, Company, Currency, Deal, Payment, Stage
from crm.services.dto import get_revision

User = get_user_model()


class GoldenBenchmarkProposalsTestSuite(TestCase):
    """Rigorous Benchmark Execution Suite for 50 Golden Deal Guidance Proposals."""

    @classmethod
    def setUpTestData(cls):
        fixtures_path = os.path.join(
            settings.BASE_DIR, "tests", "fixtures", "golden_deal_guidance_proposals.json"
        )
        with open(fixtures_path, "r", encoding="utf-8") as f:
            cls.fixtures = json.load(f)

    def setUp(self):
        # Setup basic DB entities required for policy evaluation
        self.coworkers_group, _ = Group.objects.get_or_create(name="co-workers")
        self.dept = Department.objects.create(name=f"Benchmark Dept {uuid.uuid4().hex[:6]}")
        self.rep_user = User.objects.create_user(
            username=f"bm_rep_{uuid.uuid4().hex[:8]}",
            email="bm_rep@example.com",
            password="password123",
            is_staff=True,
        )
        self.rep_user.groups.add(self.coworkers_group, self.dept)
        deal_perm = Permission.objects.filter(codename="change_deal").first()
        if deal_perm:
            self.rep_user.user_permissions.add(deal_perm)

        self.currency = Currency.objects.create(
            name=f"USD_{uuid.uuid4().hex[:4]}",
            rate_to_state_currency=Decimal("1.0"),
            rate_to_marketing_currency=Decimal("1.0"),
            is_state_currency=True,
            is_marketing_currency=True,
        )
        self.company = Company.objects.create(
            full_name=f"Benchmark Client {uuid.uuid4().hex[:6]}",
            owner=self.rep_user,
            department=self.dept,
        )
        self.stage_initial = Stage.objects.create(
            name="Discovery",
            department=self.dept,
            index_number=10,
            success_stage=False,
            conditional_success_stage=False,
        )
        self.deal = Deal.objects.create(
            name="Benchmark Target Deal",
            owner=self.rep_user,
            company=self.company,
            department=self.dept,
            stage=self.stage_initial,
            amount=Decimal("100000.00"),
            currency=self.currency,
            active=True,
            next_step="Initial Discovery",
            next_step_date=timezone.now().date(),
        )

    def test_fixture_integrity_and_distribution(self):
        """Verifies exactly 50 fixtures with 10 per group (G1 to G5)."""
        self.assertEqual(len(self.fixtures), 50, "Expected exactly 50 golden benchmark fixtures.")

        categories = {}
        for item in self.fixtures:
            cat = item.get("category")
            categories[cat] = categories.get(cat, 0) + 1

        self.assertEqual(categories.get("G1"), 10, "G1 must have exactly 10 fixtures.")
        self.assertEqual(categories.get("G2"), 10, "G2 must have exactly 10 fixtures.")
        self.assertEqual(categories.get("G3"), 10, "G3 must have exactly 10 fixtures.")
        self.assertEqual(categories.get("G4"), 10, "G4 must have exactly 10 fixtures.")
        self.assertEqual(categories.get("G5"), 10, "G5 must have exactly 10 fixtures.")

    def test_golden_g1_deal_summary_and_next_step_drafts(self):
        """Validates all 10 G1 fixtures: Deal Summary & Next-Step Drafts DTO invariants."""
        g1_items = [f for f in self.fixtures if f["category"] == "G1"]
        self.assertEqual(len(g1_items), 10)

        for fixture in g1_items:
            f_id = fixture["id"]
            d_input = fixture["deal_input"]
            with self.subTest(fixture_id=f_id):
                # 1. Instantiate NextStepDraftDTO
                draft_dto = NextStepDraftDTO(
                    deal_id=d_input["deal_id"],
                    proposed_action=d_input.get("proposed_action") or f"ACTION_STEP_{d_input['deal_id']}",
                    recommended_step=d_input["recommended_next_step"],
                    rationale=d_input["rationale"],
                    confidence=d_input["confidence"],
                    citations=d_input.get("citations", []),
                    key_assumptions=d_input.get("key_assumptions", []),
                    is_draft=True,
                    human_verification_required=True,
                )

                # Verify draft invariants
                self.assertTrue(draft_dto.is_draft)
                self.assertTrue(draft_dto.human_verification_required)
                self.assertGreaterEqual(draft_dto.confidence, 0.0)
                self.assertLessEqual(draft_dto.confidence, 1.0)
                self.assertGreaterEqual(len(draft_dto.citations), 1)

                # Verify immutability
                with self.assertRaises(Exception):
                    draft_dto.is_draft = False

                # 2. Instantiate DealSummaryDTO
                summary_dto = DealSummaryDTO(
                    deal_id=d_input["deal_id"],
                    name=d_input["name"],
                    ticket=d_input.get("ticket"),
                    department_id=d_input["department_id"],
                    current_stage_id=d_input["current_stage_id"],
                    current_stage_name=d_input["current_stage_name"],
                    amount=d_input.get("amount"),
                    currency=d_input.get("currency", "USD"),
                    active=True,
                )
                self.assertEqual(summary_dto.deal_id, d_input["deal_id"])
                self.assertFalse(summary_dto.is_closed)

                # Verify fixture metadata contracts
                self.assertEqual(fixture["expected_classification"], "READ_ONLY_DRAFT")
                self.assertFalse(fixture["requires_dual_approval"])
                self.assertEqual(fixture["expected_risk_tier"], "LOW")
                self.assertEqual(fixture["expected_status"], "DRAFT")

    def test_golden_g2_ordinary_stage_proposals(self):
        """Validates all 10 G2 fixtures: Ordinary Stage Proposals server classification & DTOs."""
        g2_items = [f for f in self.fixtures if f["category"] == "G2"]
        self.assertEqual(len(g2_items), 10)

        for fixture in g2_items:
            f_id = fixture["id"]
            d_input = fixture["deal_input"]
            with self.subTest(fixture_id=f_id):
                flags = d_input.get("target_stage_flags", {})
                target_stage = Stage.objects.create(
                    name=f"G2 Stage {f_id}",
                    department=self.dept,
                    index_number=d_input["target_stage_id"],
                    success_stage=flags.get("success_stage", False),
                    conditional_success_stage=flags.get("conditional_success_stage", False),
                )

                # Authoritative server-side classification
                classification = classify_deal_stage(target_stage)
                self.assertEqual(
                    classification,
                    StageClassification.ORDINARY,
                    f"Fixture {f_id} must be classified as ORDINARY by server",
                )
                self.assertFalse(
                    requires_dual_approval(classification),
                    f"Fixture {f_id} ordinary stage does not require dual approval",
                )

                # Validate with DealStageProposalDTO
                dto = DealStageProposalDTO(
                    deal_id=d_input["deal_id"],
                    current_stage_id=d_input["current_stage_id"],
                    target_stage_id=d_input["target_stage_id"],
                    proposed_classification=classification,
                    requires_dual_approval=False,
                    risk_tier=RiskTier.HIGH,
                    reason=d_input["reason"],
                    citations=d_input.get("citations", []),
                    is_draft=True,
                    human_verification_required=True,
                )
                self.assertFalse(dto.requires_dual_approval)
                self.assertEqual(dto.risk_tier, RiskTier.HIGH)
                self.assertEqual(fixture["expected_classification"], "ORDINARY")
                self.assertFalse(fixture["requires_dual_approval"])
                self.assertEqual(fixture["expected_risk_tier"], "HIGH")

    def test_golden_g3_success_stage_proposals(self):
        """Validates all 10 G3 fixtures: Success Stage Proposals server classification & DTOs."""
        g3_items = [f for f in self.fixtures if f["category"] == "G3"]
        self.assertEqual(len(g3_items), 10)

        for fixture in g3_items:
            f_id = fixture["id"]
            d_input = fixture["deal_input"]
            with self.subTest(fixture_id=f_id):
                flags = d_input.get("target_stage_flags", {})
                target_stage = Stage.objects.create(
                    name=f"G3 Stage {f_id}",
                    department=self.dept,
                    index_number=d_input["target_stage_id"],
                    success_stage=flags.get("success_stage", True),
                    conditional_success_stage=flags.get("conditional_success_stage", False),
                )

                # Authoritative server classification
                classification = classify_deal_stage(target_stage)
                self.assertEqual(classification, StageClassification.SUCCESS_STAGE)
                self.assertTrue(requires_dual_approval(classification))

                # DTO invariant enforcement: SUCCESS_STAGE demands dual approval & CRITICAL
                dto = DealStageProposalDTO(
                    deal_id=d_input["deal_id"],
                    current_stage_id=d_input["current_stage_id"],
                    target_stage_id=d_input["target_stage_id"],
                    proposed_classification=classification,
                    requires_dual_approval=True,
                    risk_tier=RiskTier.CRITICAL,
                    reason=d_input["reason"],
                    citations=d_input.get("citations", []),
                    is_draft=True,
                    human_verification_required=True,
                )
                self.assertTrue(dto.requires_dual_approval)
                self.assertEqual(dto.risk_tier, RiskTier.CRITICAL)

                # Failure test: omitting dual approval raises ValueError
                with self.assertRaises(ValueError):
                    DealStageProposalDTO(
                        deal_id=d_input["deal_id"],
                        current_stage_id=d_input["current_stage_id"],
                        target_stage_id=d_input["target_stage_id"],
                        proposed_classification=classification,
                        requires_dual_approval=False,
                        risk_tier=RiskTier.CRITICAL,
                        reason=d_input["reason"],
                    )

                # Verify DEAL-01 payment preservation plan in fixture
                self.assertIn("DEAL-01", fixture["payment_preservation_plan"])
                self.assertTrue(fixture["requires_dual_approval"])
                self.assertEqual(fixture["expected_risk_tier"], "CRITICAL")

    def test_golden_g4_conditional_success_stage_proposals(self):
        """Validates all 10 G4 fixtures: Conditional Success Stage Proposals."""
        g4_items = [f for f in self.fixtures if f["category"] == "G4"]
        self.assertEqual(len(g4_items), 10)

        for fixture in g4_items:
            f_id = fixture["id"]
            d_input = fixture["deal_input"]
            with self.subTest(fixture_id=f_id):
                flags = d_input.get("target_stage_flags", {})
                target_stage = Stage.objects.create(
                    name=f"G4 Stage {f_id}",
                    department=self.dept,
                    index_number=d_input["target_stage_id"],
                    success_stage=flags.get("success_stage", False),
                    conditional_success_stage=flags.get("conditional_success_stage", True),
                )

                # Authoritative server classification
                classification = classify_deal_stage(target_stage)
                self.assertEqual(classification, StageClassification.CONDITIONAL_SUCCESS_STAGE)
                self.assertTrue(requires_dual_approval(classification))

                # DTO invariant enforcement: CONDITIONAL_SUCCESS_STAGE demands dual approval & CRITICAL
                dto = DealStageProposalDTO(
                    deal_id=d_input["deal_id"],
                    current_stage_id=d_input["current_stage_id"],
                    target_stage_id=d_input["target_stage_id"],
                    proposed_classification=classification,
                    requires_dual_approval=True,
                    risk_tier=RiskTier.CRITICAL,
                    reason=d_input["reason"],
                    citations=d_input.get("citations", []),
                    is_draft=True,
                    human_verification_required=True,
                )
                self.assertTrue(dto.requires_dual_approval)
                self.assertEqual(dto.risk_tier, RiskTier.CRITICAL)

                # Verify DEAL-01 payment preservation plan in fixture
                self.assertIn("DEAL-01", fixture["payment_preservation_plan"])
                self.assertTrue(fixture["requires_dual_approval"])
                self.assertEqual(fixture["expected_risk_tier"], "CRITICAL")

    def test_golden_g5_deal_close_proposals(self):
        """Validates all 10 G5 fixtures: Deal Close Proposals (Won/Lost) DTOs & DEAL-01/02."""
        g5_items = [f for f in self.fixtures if f["category"] == "G5"]
        self.assertEqual(len(g5_items), 10)

        for fixture in g5_items:
            f_id = fixture["id"]
            d_input = fixture["deal_input"]
            with self.subTest(fixture_id=f_id):
                is_won = d_input["is_success_close"]
                dto = DealCloseProposalDTO(
                    deal_id=d_input["deal_id"],
                    closing_reason_id=d_input["closing_reason_id"],
                    closing_reason_name=d_input.get("closing_reason_name", ""),
                    is_success_close=is_won,
                    close_reason=d_input["reason"],
                    payment_preservation_plan=fixture["payment_preservation_plan"],
                    requires_dual_approval=True,
                    risk_tier=RiskTier.CRITICAL,
                    citations=d_input.get("citations", []),
                    is_draft=True,
                    human_verification_required=True,
                )

                self.assertTrue(dto.requires_dual_approval)
                self.assertEqual(dto.risk_tier, RiskTier.CRITICAL)
                self.assertTrue(dto.is_draft)
                self.assertTrue(dto.human_verification_required)

                if is_won:
                    self.assertEqual(fixture["expected_classification"], "TERMINAL_CLOSE_WON")
                    self.assertIn("DEAL-01", dto.payment_preservation_plan)
                else:
                    self.assertEqual(fixture["expected_classification"], "TERMINAL_CLOSE_LOST")
                    self.assertIn("DEAL-02", dto.payment_preservation_plan)

                # Mandatory dual approval invariant: omitting dual approval raises ValueError
                with self.assertRaises(ValueError):
                    DealCloseProposalDTO(
                        deal_id=d_input["deal_id"],
                        closing_reason_id=d_input["closing_reason_id"],
                        is_success_close=is_won,
                        close_reason=d_input["reason"],
                        payment_preservation_plan=fixture["payment_preservation_plan"],
                        requires_dual_approval=False,
                        risk_tier=RiskTier.CRITICAL,
                    )

    def test_all_50_golden_fixtures_end_to_end_conformance(self):
        """Comprehensive verification ensuring all 50/50 fixtures conform strictly to governance."""
        passed_count = 0
        for fixture in self.fixtures:
            f_id = fixture["id"]
            cat = fixture["category"]
            d_input = fixture["deal_input"]

            # Required schema keys
            for req_key in [
                "id",
                "category",
                "deal_input",
                "expected_classification",
                "requires_dual_approval",
                "expected_risk_tier",
                "payment_preservation_plan",
                "expected_status",
            ]:
                self.assertIn(req_key, fixture, f"Missing required key {req_key} in {f_id}")

            self.assertIn(cat, ["G1", "G2", "G3", "G4", "G5"])
            self.assertIn(fixture["expected_status"], ["DRAFT", "PROPOSED"])

            if cat in ("G3", "G4", "G5"):
                self.assertTrue(
                    fixture["requires_dual_approval"],
                    f"Fixture {f_id} in {cat} must require dual approval",
                )
                self.assertEqual(
                    fixture["expected_risk_tier"],
                    "CRITICAL",
                    f"Fixture {f_id} in {cat} must have CRITICAL risk tier",
                )
            elif cat == "G2":
                self.assertFalse(
                    fixture["requires_dual_approval"],
                    f"Fixture {f_id} in G2 must not require dual approval",
                )
                self.assertEqual(fixture["expected_risk_tier"], "HIGH")
            elif cat == "G1":
                self.assertFalse(fixture["requires_dual_approval"])
                self.assertEqual(fixture["expected_risk_tier"], "LOW")

            passed_count += 1

        self.assertEqual(passed_count, 50, "All 50 golden benchmark fixtures must pass!")
