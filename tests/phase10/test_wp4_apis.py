"""
Test Suite for Phase 10 WP4: Deal Guidance & Dual-Approval Governance REST APIs.
Covers:
- GET  /deals/{deal_id}/ai-brief (INVAR-P10-01: Zero DB mutation, 200, 401, 403, 404)
- POST /deals/{deal_id}/next-step-drafts (INVAR-P10-01: Draft guarantees, 200, 400, 401, 403, 404)
- POST /deals/{deal_id}/stage-proposals (INVAR-P10-02: Server classification, 201, 400, 401, 403, 404, 409)
- POST /deals/{deal_id}/close-proposals (INVAR-P10-03: Dual approval & CRITICAL, 201, 400, 401, 403, 404, 409)
- POST /proposals/{proposal_id}/approve (PARTIALLY_APPROVED, APPROVED, Anti-Self Approval 403, 409)
- POST /proposals/{proposal_id}/reject (Fast-fail REJECTED 200, <10 chars 400, 403, 409)
"""

from decimal import Decimal
import json
import uuid
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.test import Client, TestCase
from django.utils import timezone

from agent_runtime.models import (
    ActionProposal,
    ApprovalRole,
    ProposalStatus,
    RiskTier,
    StageClassification,
)
from agent_runtime.services.deal_guidance import (
    create_deal_close_proposal,
    create_deal_stage_proposal,
)
from common.models import Department
from crm.models import ClosingReason, Company, Contact, Currency, Deal, Payment, Stage
from crm.services.dto import get_revision

User = get_user_model()


class WP4DealGuidanceAPITestCase(TestCase):
    """Integration and Unit Test Suite for Phase 10 WP4 REST APIs."""

    def setUp(self):
        self.client = Client()

        # 1. Groups & Departments
        self.coworkers_group, _ = Group.objects.get_or_create(name="co-workers")
        self.chiefs_group, _ = Group.objects.get_or_create(name="chiefs")
        self.dept_sales = Department.objects.create(name=f"Sales Dept WP4 {uuid.uuid4().hex[:6]}")
        self.dept_other = Department.objects.create(name=f"Other Dept WP4 {uuid.uuid4().hex[:6]}")

        # 2. Users
        # Deal Owner (Sales Rep)
        self.rep_user = User.objects.create_user(
            username=f"rep_{uuid.uuid4().hex[:8]}",
            email="rep@sales.local",
            password="password123",
            is_staff=True,
        )
        self.rep_user.groups.add(self.coworkers_group, self.dept_sales)

        # Department Chief
        self.chief_user = User.objects.create_user(
            username=f"chief_{uuid.uuid4().hex[:8]}",
            email="chief@sales.local",
            password="password123",
            is_staff=True,
        )
        self.chief_user.groups.add(self.coworkers_group, self.chiefs_group, self.dept_sales)

        # Superuser / Admin
        self.admin_user = User.objects.create_superuser(
            username=f"admin_{uuid.uuid4().hex[:8]}",
            email="admin@sales.local",
            password="password123",
        )

        # Outsider user (Different Department)
        self.outsider_user = User.objects.create_user(
            username=f"outsider_{uuid.uuid4().hex[:8]}",
            email="outsider@other.local",
            password="password123",
            is_staff=True,
        )
        self.outsider_user.groups.add(self.coworkers_group, self.dept_other)

        # Other department chief
        self.other_chief = User.objects.create_user(
            username=f"otherchief_{uuid.uuid4().hex[:8]}",
            email="otherchief@other.local",
            password="password123",
            is_staff=True,
        )
        self.other_chief.groups.add(self.coworkers_group, self.chiefs_group, self.dept_other)

        # 3. CRM Currency, Company, Contact
        self.currency = Currency.objects.create(
            name=f"USD_{uuid.uuid4().hex[:4]}",
            rate_to_state_currency=Decimal("1.0"),
            rate_to_marketing_currency=Decimal("1.0"),
            is_state_currency=True,
            is_marketing_currency=True,
        )
        self.company = Company.objects.create(
            full_name=f"Enterprise Tech {uuid.uuid4().hex[:6]}",
            owner=self.rep_user,
            department=self.dept_sales,
        )
        self.contact = Contact.objects.create(
            first_name="Alice",
            last_name="Smith",
            email="alice@tech.local",
            company=self.company,
            owner=self.rep_user,
            department=self.dept_sales,
        )

        # 4. Stages
        self.stage_discovery = Stage.objects.create(
            name="Discovery",
            department=self.dept_sales,
            index_number=10,
            default=True,
        )
        self.stage_proposal = Stage.objects.create(
            name="Proposal Review",
            department=self.dept_sales,
            index_number=20,
        )
        self.stage_won = Stage.objects.create(
            name="Closed Won",
            department=self.dept_sales,
            index_number=90,
            success_stage=True,
        )
        self.stage_conditional = Stage.objects.create(
            name="Won with Deposit",
            department=self.dept_sales,
            index_number=80,
            conditional_success_stage=True,
        )

        # 5. Closing Reasons
        self.close_reason_won = ClosingReason.objects.create(
            name="Executed Master Agreement",
            department=self.dept_sales,
            success_reason=True,
            index_number=1,
        )
        self.close_reason_lost = ClosingReason.objects.create(
            name="Competitor Price Mismatch",
            department=self.dept_sales,
            success_reason=False,
            index_number=2,
        )

        # 6. Deal
        self.deal = Deal.objects.create(
            name=f"Strategic Cloud Platform {uuid.uuid4().hex[:6]}",
            ticket="TKT-2026-WP4",
            owner=self.rep_user,
            department=self.dept_sales,
            company=self.company,
            contact=self.contact,
            currency=self.currency,
            stage=self.stage_discovery,
            amount=Decimal("250000.00"),
            next_step="Executive Briefing",
            next_step_date=timezone.now().date(),
            workflow="2026-10-01 - Pipeline created\n2026-10-05 - Initial call completed",
            active=True,
        )

    # =========================================================================
    # Group A: Deal AI Brief (GET /deals/{deal_id}/ai-brief)
    # =========================================================================

    def test_ai_brief_success_200(self):
        """Deal owner retrieves AI brief with complete metadata and payment counts."""
        Payment.objects.create(
            deal=self.deal,
            amount=Decimal("50000.00"),
            currency=self.currency,
            status=Payment.RECEIVED,
        )
        Payment.objects.create(
            deal=self.deal,
            amount=Decimal("100000.00"),
            currency=self.currency,
            status=Payment.GUARANTEED,
        )

        self.client.force_login(self.rep_user)
        response = self.client.get(f"/deals/{self.deal.id}/ai-brief")
        self.assertEqual(response.status_code, 200)

        data = response.json()
        self.assertTrue(data.get("success"))
        brief = data.get("data", {})
        self.assertEqual(brief.get("deal_id"), self.deal.id)
        self.assertEqual(brief.get("name"), self.deal.name)
        self.assertEqual(brief.get("current_stage_name"), "Discovery")
        self.assertEqual(brief.get("received_payments_count"), 1)
        self.assertEqual(brief.get("scheduled_payments_count"), 1)
        self.assertEqual(len(brief.get("workflow", [])), 2)

    def test_ai_brief_url_alias_200(self):
        """AI brief is accessible via /api/v1/deals/{deal_id}/ai-brief."""
        self.client.force_login(self.chief_user)
        response = self.client.get(f"/api/v1/deals/{self.deal.id}/ai-brief")
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.json().get("success"))

    def test_ai_brief_unauthenticated_401(self):
        """Unauthenticated user receives HTTP 401."""
        response = self.client.get(f"/deals/{self.deal.id}/ai-brief")
        self.assertEqual(response.status_code, 401)
        data = response.json()
        self.assertFalse(data.get("success"))
        self.assertEqual(data.get("error", {}).get("code"), "AUTHENTICATION_REQUIRED")

    def test_ai_brief_nonexistent_deal_404(self):
        """Querying a non-existent deal ID returns HTTP 404 NOT_FOUND."""
        self.client.force_login(self.rep_user)
        response = self.client.get("/deals/9999999/ai-brief")
        self.assertEqual(response.status_code, 404)
        data = response.json()
        self.assertFalse(data.get("success"))
        self.assertEqual(data.get("error", {}).get("code"), "NOT_FOUND")

    def test_ai_brief_cross_department_forbidden_403(self):
        """Outsider user from another department receives HTTP 403 FORBIDDEN."""
        self.client.force_login(self.outsider_user)
        response = self.client.get(f"/deals/{self.deal.id}/ai-brief")
        self.assertEqual(response.status_code, 403)
        data = response.json()
        self.assertFalse(data.get("success"))
        self.assertEqual(data.get("error", {}).get("code"), "FORBIDDEN")

    def test_ai_brief_zero_mutation_invar_p10_01(self):
        """Calling AI brief strictly causes zero database mutations on Deal or Payments."""
        initial_revision = get_revision(self.deal)
        initial_workflow = self.deal.workflow

        self.client.force_login(self.rep_user)
        response = self.client.get(f"/deals/{self.deal.id}/ai-brief")
        self.assertEqual(response.status_code, 200)

        self.deal.refresh_from_db()
        self.assertEqual(get_revision(self.deal), initial_revision)
        self.assertEqual(self.deal.workflow, initial_workflow)

    # =========================================================================
    # Group B: Deal Next Step Drafts (POST /deals/{deal_id}/next-step-drafts)
    # =========================================================================

    def test_next_step_draft_success_200(self):
        """Deal owner requests next step draft -> returns DTO with is_draft=True."""
        self.client.force_login(self.rep_user)
        payload = {
            "proposed_action": "SEND_CONTRACT_REVISION",
            "recommended_step": "Transmit revised enterprise redlines to legal counsel.",
            "rationale": "Pricing confirmed and procurement approved scope.",
            "confidence": 0.92,
            "citations": ["email_exchange_20261005", "legal_brief_v2"],
        }
        response = self.client.post(
            f"/deals/{self.deal.id}/next-step-drafts",
            data=json.dumps(payload),
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertTrue(data.get("success"))
        draft = data.get("data", {})
        self.assertEqual(draft.get("deal_id"), self.deal.id)
        self.assertTrue(draft.get("is_draft"))
        self.assertTrue(draft.get("human_verification_required"))
        self.assertEqual(draft.get("proposed_action"), "SEND_CONTRACT_REVISION")
        self.assertEqual(draft.get("confidence"), 0.92)

    def test_next_step_draft_url_alias_200(self):
        """Next step draft accessible via /api/v1/deals/{deal_id}/next-step-drafts."""
        self.client.force_login(self.rep_user)
        response = self.client.post(
            f"/api/v1/deals/{self.deal.id}/next-step-drafts",
            data=json.dumps({"recommended_step": "Follow up with CIO."}),
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.json().get("success"))

    def test_next_step_draft_unauthenticated_401(self):
        """Unauthenticated POST returns HTTP 401."""
        response = self.client.post(
            f"/deals/{self.deal.id}/next-step-drafts",
            data=json.dumps({"action": "PING"}),
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 401)
        self.assertEqual(response.json().get("error", {}).get("code"), "AUTHENTICATION_REQUIRED")

    def test_next_step_draft_nonexistent_deal_404(self):
        """Posting draft for non-existent deal ID returns HTTP 404."""
        self.client.force_login(self.rep_user)
        response = self.client.post(
            "/deals/9999999/next-step-drafts",
            data=json.dumps({"action": "PING"}),
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 404)

    def test_next_step_draft_cross_department_forbidden_403(self):
        """User from outside department receives HTTP 403."""
        self.client.force_login(self.outsider_user)
        response = self.client.post(
            f"/deals/{self.deal.id}/next-step-drafts",
            data=json.dumps({"action": "PING"}),
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 403)

    def test_next_step_draft_forbidden_client_key_400(self):
        """Payload containing client-authority keys (actor_id, is_superuser) returns HTTP 400."""
        self.client.force_login(self.rep_user)
        payload = {
            "actor_id": 999,
            "action": "PING",
        }
        response = self.client.post(
            f"/deals/{self.deal.id}/next-step-drafts",
            data=json.dumps(payload),
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.json().get("error", {}).get("code"), "VALIDATION_ERROR")

    def test_next_step_draft_zero_mutation_invar_p10_01(self):
        """Next step draft generation strictly avoids mutating CRM Deal table."""
        initial_revision = get_revision(self.deal)
        self.client.force_login(self.rep_user)
        response = self.client.post(
            f"/deals/{self.deal.id}/next-step-drafts",
            data=json.dumps({"recommended_step": "Draft meeting agenda"}),
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 200)

        self.deal.refresh_from_db()
        self.assertEqual(get_revision(self.deal), initial_revision)

    # =========================================================================
    # Group C: Deal Stage Proposals (POST /deals/{deal_id}/stage-proposals)
    # =========================================================================

    def test_stage_proposal_ordinary_stage_success_201(self):
        """Proposing transition to ordinary stage creates proposal with single-approval (risk HIGH)."""
        self.client.force_login(self.rep_user)
        payload = {
            "target_stage_id": self.stage_proposal.id,
            "reason": "Technical scoping complete. Advancing to formal commercial proposal.",
            "expected_revision": get_revision(self.deal),
        }
        response = self.client.post(
            f"/deals/{self.deal.id}/stage-proposals",
            data=json.dumps(payload),
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 201)
        data = response.json()
        self.assertTrue(data.get("success"))
        prop = data.get("data", {})
        self.assertFalse(prop.get("requires_dual_approval"))
        self.assertEqual(prop.get("risk_tier"), RiskTier.HIGH)
        self.assertEqual(prop.get("status"), ProposalStatus.PROPOSED)

    def test_stage_proposal_success_stage_dual_approval_201(self):
        """Proposing transition to Closed Won sets requires_dual_approval=True and risk CRITICAL."""
        self.client.force_login(self.rep_user)
        payload = {
            "target_stage_id": self.stage_won.id,
            "reason": "Enterprise contract signed with wire transfer initiated.",
            "expected_revision": get_revision(self.deal),
        }
        response = self.client.post(
            f"/deals/{self.deal.id}/stage-proposals",
            data=json.dumps(payload),
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 201)
        data = response.json()
        self.assertTrue(data.get("success"))
        prop = data.get("data", {})
        self.assertTrue(prop.get("requires_dual_approval"))
        self.assertEqual(prop.get("risk_tier"), RiskTier.CRITICAL)
        self.assertEqual(
            prop.get("sanitized_input", {}).get("classification"),
            StageClassification.SUCCESS_STAGE.value,
        )

    def test_stage_proposal_conditional_success_stage_dual_approval_201(self):
        """Proposing transition to Conditional Success enforces CRITICAL and dual-approval (INVAR-P10-04)."""
        self.client.force_login(self.rep_user)
        payload = {
            "target_stage_id": self.stage_conditional.id,
            "reason": "Advance deposit received. Commercial agreement signed.",
            "expected_revision": get_revision(self.deal),
        }
        response = self.client.post(
            f"/api/v1/deals/{self.deal.id}/stage-proposals",
            data=json.dumps(payload),
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 201)
        prop = response.json().get("data", {})
        self.assertTrue(prop.get("requires_dual_approval"))
        self.assertEqual(prop.get("risk_tier"), RiskTier.CRITICAL)
        self.assertEqual(
            prop.get("sanitized_input", {}).get("classification"),
            StageClassification.CONDITIONAL_SUCCESS_STAGE.value,
        )

    def test_stage_proposal_unauthenticated_401(self):
        """Unauthenticated proposal POST returns HTTP 401."""
        response = self.client.post(
            f"/deals/{self.deal.id}/stage-proposals",
            data=json.dumps({"target_stage_id": self.stage_proposal.id, "reason": "Test"}),
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 401)

    def test_stage_proposal_nonexistent_deal_404(self):
        """Proposing stage change on non-existent deal returns HTTP 404."""
        self.client.force_login(self.rep_user)
        response = self.client.post(
            "/deals/9999999/stage-proposals",
            data=json.dumps({"target_stage_id": self.stage_proposal.id, "reason": "Test"}),
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 404)

    def test_stage_proposal_nonexistent_stage_404(self):
        """Proposing non-existent target stage ID returns HTTP 404."""
        self.client.force_login(self.rep_user)
        response = self.client.post(
            f"/deals/{self.deal.id}/stage-proposals",
            data=json.dumps({"target_stage_id": 999999, "reason": "Nonexistent stage"}),
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 404)

    def test_stage_proposal_cross_department_forbidden_403(self):
        """Outsider user cannot propose stage changes for deal in another department."""
        self.client.force_login(self.outsider_user)
        response = self.client.post(
            f"/deals/{self.deal.id}/stage-proposals",
            data=json.dumps({"target_stage_id": self.stage_proposal.id, "reason": "Test"}),
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 403)

    def test_stage_proposal_stale_revision_409(self):
        """Mismatched expected_revision raises HTTP 409 STALE_REVISION."""
        self.client.force_login(self.rep_user)
        payload = {
            "target_stage_id": self.stage_proposal.id,
            "reason": "Advancing pipeline stage.",
            "expected_revision": "stale_hash_from_old_client_read",
        }
        response = self.client.post(
            f"/deals/{self.deal.id}/stage-proposals",
            data=json.dumps(payload),
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 409)
        self.assertEqual(response.json().get("error", {}).get("code"), "STALE_REVISION")

    def test_stage_proposal_rejects_client_classification_invar_p10_02(self):
        """Client attempting to self-classify with conflicting classification is rejected (HTTP 400)."""
        self.client.force_login(self.rep_user)
        payload = {
            "target_stage_id": self.stage_won.id,
            "reason": "Attempting to bypass dual approval with fake classification.",
            "classification": "ORDINARY_STAGE",
            "expected_revision": get_revision(self.deal),
        }
        response = self.client.post(
            f"/deals/{self.deal.id}/stage-proposals",
            data=json.dumps(payload),
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.json().get("error", {}).get("code"), "CLIENT_AUTHORITY_VIOLATION")

    def test_stage_proposal_enforces_authoritative_classification_invar_p10_02(self):
        """Even if client omits classification, server authoritative classification is set in proposal."""
        self.client.force_login(self.rep_user)
        payload = {
            "target_stage_id": self.stage_won.id,
            "reason": "Closed contract milestone achieved.",
            "expected_revision": get_revision(self.deal),
        }
        response = self.client.post(
            f"/deals/{self.deal.id}/stage-proposals",
            data=json.dumps(payload),
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 201)
        prop = response.json().get("data", {})
        self.assertEqual(
            prop.get("sanitized_input", {}).get("classification"),
            StageClassification.SUCCESS_STAGE.value,
        )

    def test_stage_proposal_missing_fields_400(self):
        """Missing target_stage_id or reason returns HTTP 400 VALIDATION_ERROR."""
        self.client.force_login(self.rep_user)
        response = self.client.post(
            f"/deals/{self.deal.id}/stage-proposals",
            data=json.dumps({"reason": "Missing stage"}),
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 400)

        response2 = self.client.post(
            f"/deals/{self.deal.id}/stage-proposals",
            data=json.dumps({"target_stage_id": self.stage_proposal.id, "reason": ""}),
            content_type="application/json",
        )
        self.assertEqual(response2.status_code, 400)

    def test_stage_proposal_same_stage_transition_400(self):
        """Proposing transition to the deal's current stage returns HTTP 400."""
        self.client.force_login(self.rep_user)
        response = self.client.post(
            f"/deals/{self.deal.id}/stage-proposals",
            data=json.dumps({
                "target_stage_id": self.stage_discovery.id,  # Current stage is Discovery
                "reason": "Transitioning to same stage",
                "expected_revision": get_revision(self.deal),
            }),
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 400)

    # =========================================================================
    # Group D: Deal Close Proposals (POST /deals/{deal_id}/close-proposals)
    # =========================================================================

    def test_close_proposal_won_success_201(self):
        """Closing deal as won creates proposal with dual-approval strictly required."""
        self.client.force_login(self.rep_user)
        payload = {
            "success_reason": True,
            "close_reason_id": self.close_reason_won.id,
            "reason": "All contractual obligations executed and signature recorded.",
            "expected_revision": get_revision(self.deal),
        }
        response = self.client.post(
            f"/deals/{self.deal.id}/close-proposals",
            data=json.dumps(payload),
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 201)
        data = response.json()
        self.assertTrue(data.get("success"))
        prop = data.get("data", {})
        self.assertTrue(prop.get("requires_dual_approval"))
        self.assertEqual(prop.get("risk_tier"), RiskTier.CRITICAL)
        self.assertEqual(prop.get("action_key"), "CRM_CLOSE_DEAL")
        self.assertTrue(prop.get("sanitized_input", {}).get("is_success_close"))

    def test_close_proposal_lost_success_201(self):
        """Closing deal as lost creates proposal preserving received payments under DEAL-02."""
        self.client.force_login(self.rep_user)
        payload = {
            "success_reason": False,
            "close_reason_id": self.close_reason_lost.id,
            "reason": "Prospect chose internal development over commercial solution.",
            "expected_revision": get_revision(self.deal),
        }
        response = self.client.post(
            f"/api/v1/deals/{self.deal.id}/close-proposals",
            data=json.dumps(payload),
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 201)
        prop = response.json().get("data", {})
        self.assertTrue(prop.get("requires_dual_approval"))
        self.assertEqual(prop.get("risk_tier"), RiskTier.CRITICAL)
        self.assertFalse(prop.get("sanitized_input", {}).get("is_success_close"))
        self.assertIn("DEAL-02", prop.get("sanitized_input", {}).get("payment_preservation_plan"))

    def test_close_proposal_unauthenticated_401(self):
        """Unauthenticated close proposal POST returns HTTP 401."""
        response = self.client.post(
            f"/deals/{self.deal.id}/close-proposals",
            data=json.dumps({"success_reason": True, "close_reason_id": 1, "reason": "Test"}),
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 401)

    def test_close_proposal_nonexistent_deal_404(self):
        """Closing non-existent deal returns HTTP 404."""
        self.client.force_login(self.rep_user)
        response = self.client.post(
            "/deals/9999999/close-proposals",
            data=json.dumps({
                "success_reason": True,
                "close_reason_id": self.close_reason_won.id,
                "reason": "Test",
            }),
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 404)

    def test_close_proposal_nonexistent_reason_404(self):
        """Closing with non-existent closing reason ID returns HTTP 404."""
        self.client.force_login(self.rep_user)
        response = self.client.post(
            f"/deals/{self.deal.id}/close-proposals",
            data=json.dumps({
                "success_reason": True,
                "close_reason_id": 999999,
                "reason": "Test",
            }),
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 404)

    def test_close_proposal_cross_department_forbidden_403(self):
        """User from other department cannot propose closing deal."""
        self.client.force_login(self.outsider_user)
        response = self.client.post(
            f"/deals/{self.deal.id}/close-proposals",
            data=json.dumps({
                "success_reason": True,
                "close_reason_id": self.close_reason_won.id,
                "reason": "Test",
            }),
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 403)

    def test_close_proposal_stale_revision_409(self):
        """Stale revision on deal close raises HTTP 409 STALE_REVISION."""
        self.client.force_login(self.rep_user)
        payload = {
            "success_reason": True,
            "close_reason_id": self.close_reason_won.id,
            "reason": "Deal closed.",
            "expected_revision": "outdated_deal_rev_000",
        }
        response = self.client.post(
            f"/deals/{self.deal.id}/close-proposals",
            data=json.dumps(payload),
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 409)

    def test_close_proposal_missing_fields_400(self):
        """Missing success_reason, close_reason_id, or reason returns HTTP 400."""
        self.client.force_login(self.rep_user)
        response = self.client.post(
            f"/deals/{self.deal.id}/close-proposals",
            data=json.dumps({"close_reason_id": self.close_reason_won.id, "reason": "Test"}),
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 400)

        response2 = self.client.post(
            f"/deals/{self.deal.id}/close-proposals",
            data=json.dumps({"success_reason": True, "reason": "Test"}),
            content_type="application/json",
        )
        self.assertEqual(response2.status_code, 400)

    # =========================================================================
    # Group E: Governance Dual-Approval Approve (POST /proposals/{id}/approve)
    # =========================================================================

    def _create_dual_approval_proposal(self) -> ActionProposal:
        """Helper to create a dual-approval deal stage proposal."""
        return create_deal_stage_proposal(
            deal_id=self.deal.id,
            target_stage_id=self.stage_won.id,
            actor=self.rep_user,
            reason="Won stage transition for enterprise contract.",
        )

    def test_governance_dual_approval_first_approval_partially_approved_200(self):
        """First approval by Chief returns PARTIALLY_APPROVED and is_partially_approved=True."""
        proposal = self._create_dual_approval_proposal()
        self.client.force_login(self.chief_user)

        response = self.client.post(
            f"/proposals/{proposal.id}/approve",
            data=json.dumps({
                "role": "CHIEF",
                "note": "Sales Chief preliminary approval.",
                "expected_revision": proposal.revision,
            }),
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertTrue(data.get("success"))
        result = data.get("data", {})
        self.assertEqual(result.get("status"), ProposalStatus.PARTIALLY_APPROVED.value)
        self.assertTrue(result.get("is_partially_approved"))
        self.assertEqual(result.get("approval_role"), ApprovalRole.CHIEF.value)

        proposal.refresh_from_db()
        self.assertEqual(proposal.status, ProposalStatus.PARTIALLY_APPROVED)

    def test_governance_dual_approval_second_approval_approved_200(self):
        """Second approval by Record Owner completes dual approval: returns APPROVED and is_partially_approved=False."""
        proposal = self._create_dual_approval_proposal()

        # Step 1: Chief approves
        self.client.force_login(self.chief_user)
        res1 = self.client.post(
            f"/api/v1/governance/proposals/{proposal.id}/approve/",
            data=json.dumps({"role": "CHIEF", "note": "Chief approved"}),
            content_type="application/json",
        )
        self.assertEqual(res1.status_code, 200)
        self.assertTrue(res1.json().get("data", {}).get("is_partially_approved"))

        proposal.refresh_from_db()

        # Step 2: Record Owner approves
        self.client.force_login(self.rep_user)
        res2 = self.client.post(
            f"/proposals/{proposal.id}/approve",
            data=json.dumps({
                "role": "RECORD_OWNER",
                "note": "Deal Owner confirmation.",
                "expected_revision": proposal.revision,
            }),
            content_type="application/json",
        )
        self.assertEqual(res2.status_code, 200)
        data2 = res2.json()
        self.assertTrue(data2.get("success"))
        result2 = data2.get("data", {})
        self.assertEqual(result2.get("status"), ProposalStatus.APPROVED.value)
        self.assertFalse(result2.get("is_partially_approved"))

        proposal.refresh_from_db()
        self.assertIn(proposal.status, (ProposalStatus.APPROVED, ProposalStatus.EXECUTED))
        self.assertEqual(proposal.approvals.count(), 2)

    def test_governance_anti_self_approval_violation_403(self):
        """Chief attempting to approve second time on same proposal is blocked with HTTP 403."""
        proposal = self._create_dual_approval_proposal()

        # Step 1: Chief approves
        self.client.force_login(self.chief_user)
        res1 = self.client.post(
            f"/proposals/{proposal.id}/approve",
            data=json.dumps({"role": "CHIEF", "note": "Chief 1st approval"}),
            content_type="application/json",
        )
        self.assertEqual(res1.status_code, 200)

        proposal.refresh_from_db()

        # Step 2: Same Chief tries to approve second time
        res2 = self.client.post(
            f"/proposals/{proposal.id}/approve",
            data=json.dumps({"role": "CHIEF", "note": "Chief trying to sign second time"}),
            content_type="application/json",
        )
        self.assertEqual(res2.status_code, 403)
        self.assertEqual(res2.json().get("error", {}).get("code"), "INVARIANT_VIOLATION")

    def test_governance_approve_cross_department_forbidden_403(self):
        """Chief of another department trying to approve proposal is blocked with HTTP 403."""
        proposal = self._create_dual_approval_proposal()
        self.client.force_login(self.other_chief)

        response = self.client.post(
            f"/proposals/{proposal.id}/approve",
            data=json.dumps({"role": "CHIEF", "note": "Cross-department approval attempt"}),
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 403)
        self.assertEqual(response.json().get("error", {}).get("code"), "FORBIDDEN")

    def test_governance_approve_stale_revision_409(self):
        """Passing stale expected_revision returns HTTP 409 REVISION_CONFLICT."""
        proposal = self._create_dual_approval_proposal()
        self.client.force_login(self.chief_user)

        response = self.client.post(
            f"/proposals/{proposal.id}/approve",
            data=json.dumps({
                "expected_revision": proposal.revision + 5,
                "role": "CHIEF",
            }),
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 409)
        self.assertEqual(response.json().get("error", {}).get("code"), "REVISION_CONFLICT")

    def test_governance_approve_unauthenticated_401(self):
        """Unauthenticated user calling approve returns HTTP 401."""
        proposal = self._create_dual_approval_proposal()
        response = self.client.post(
            f"/proposals/{proposal.id}/approve",
            data=json.dumps({}),
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 401)

    def test_governance_approve_nonexistent_proposal_404(self):
        """Approving non-existent proposal UUID returns HTTP 404."""
        self.client.force_login(self.admin_user)
        response = self.client.post(
            f"/proposals/{uuid.uuid4()}/approve",
            data=json.dumps({}),
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 404)

    # =========================================================================
    # Group F: Governance Fast-Fail Reject (POST /proposals/{id}/reject)
    # =========================================================================

    def test_governance_reject_fast_fail_success_200(self):
        """Authorized user rejects proposal with reason >= 10 chars -> terminates proposal immediately (HTTP 200)."""
        proposal = self._create_dual_approval_proposal()
        self.client.force_login(self.chief_user)

        response = self.client.post(
            f"/proposals/{proposal.id}/reject",
            data=json.dumps({
                "rejection_reason": "Pricing terms do not satisfy minimum margin thresholds.",
                "note": "Rejected by Sales Chief.",
                "role": "CHIEF",
            }),
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertTrue(data.get("success"))
        self.assertEqual(data.get("data", {}).get("status"), ProposalStatus.REJECTED.value)

        proposal.refresh_from_db()
        self.assertEqual(proposal.status, ProposalStatus.REJECTED)
        self.assertEqual(
            proposal.rejection_reason,
            "Pricing terms do not satisfy minimum margin thresholds.",
        )
        self.assertEqual(proposal.rejected_by, self.chief_user)

    def test_governance_reject_url_alias_200(self):
        """Reject accessible via /api/v1/governance/proposals/{proposal_id}/reject/."""
        proposal = self._create_dual_approval_proposal()
        self.client.force_login(self.admin_user)

        response = self.client.post(
            f"/api/v1/governance/proposals/{proposal.id}/reject/",
            data=json.dumps({
                "rejection_reason": "Administrative cancellation of invalid proposal.",
            }),
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.json().get("success"))

    def test_governance_reject_short_reason_400(self):
        """Rejection reason under 10 non-whitespace characters returns HTTP 400."""
        proposal = self._create_dual_approval_proposal()
        self.client.force_login(self.chief_user)

        response = self.client.post(
            f"/proposals/{proposal.id}/reject",
            data=json.dumps({"rejection_reason": "too short"}),
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 400)
        self.assertEqual(
            response.json().get("error", {}).get("code"),
            "INVALID_REJECTION_REASON",
        )

    def test_governance_reject_stale_revision_409(self):
        """Stale expected_revision on rejection returns HTTP 409 REVISION_CONFLICT."""
        proposal = self._create_dual_approval_proposal()
        self.client.force_login(self.chief_user)

        response = self.client.post(
            f"/proposals/{proposal.id}/reject",
            data=json.dumps({
                "rejection_reason": "Valid rejection explanation exceeding ten characters.",
                "expected_revision": proposal.revision + 3,
            }),
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 409)
        self.assertEqual(response.json().get("error", {}).get("code"), "REVISION_CONFLICT")

    def test_governance_reject_unauthenticated_401(self):
        """Unauthenticated user calling reject returns HTTP 401."""
        proposal = self._create_dual_approval_proposal()
        response = self.client.post(
            f"/proposals/{proposal.id}/reject",
            data=json.dumps({"rejection_reason": "Legitimate reason exceeding ten chars."}),
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 401)

    def test_governance_reject_nonexistent_proposal_404(self):
        """Rejecting non-existent proposal UUID returns HTTP 404."""
        self.client.force_login(self.admin_user)
        response = self.client.post(
            f"/proposals/{uuid.uuid4()}/reject",
            data=json.dumps({"rejection_reason": "Legitimate reason exceeding ten chars."}),
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 404)

    def test_governance_reject_forbidden_403(self):
        """User from other department without permissions receives HTTP 403 on reject."""
        proposal = self._create_dual_approval_proposal()
        self.client.force_login(self.outsider_user)

        response = self.client.post(
            f"/proposals/{proposal.id}/reject",
            data=json.dumps({
                "rejection_reason": "Unauthorized attempt to terminate sales proposal.",
            }),
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 403)
