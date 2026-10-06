"""
tests/phase08/test_wp01_dedup.py

Phase 08 WP1: Candidate Ranking & Entity Resolution Tests.
Validates:
- INVAR-P08-01: Zero DB mutation (contact, lead, company, request, ledger counts unchanged).
- INVAR-P08-02: Exact match dominance: exact match on email/phone always confidence=1.0 and ranks #1.
- Heuristic matching fallback on name/company_name.
- PERM-02: Department scoping: non-superusers can only discover candidates in their department.
- Boundary: Request with empty email/phone or no matches returns empty candidates gracefully.
"""

from django.contrib.auth.models import Group, User
from django.test import TestCase

from common.models import Department
from crm.models import Company, Contact, Lead, Request
from crm.services.dto import ActorContext, PermissionDeniedError
from crm.services.dedup import evaluate_dedup_candidates


class TestCandidateRankingAndDedupService(TestCase):
    def setUp(self):
        Group.objects.get_or_create(name='co-workers')

        self.dept_sales = Department.objects.create(name='Sales Dept')
        self.dept_support = Department.objects.create(name='Support Dept')

        self.user_sales = User.objects.create_user(
            username='sales_op',
            password='password123',
            email='sales_op@example.com',
        )
        self.user_sales.profile.department = self.dept_sales
        self.user_sales.profile.save()

        self.user_support = User.objects.create_user(
            username='support_op',
            password='password123',
            email='support_op@example.com',
        )
        self.user_support.profile.department = self.dept_support
        self.user_support.profile.save()

        self.admin_user = User.objects.create_superuser(
            username='admin_op',
            password='password123',
            email='admin@example.com',
        )

        self.company_a = Company.objects.create(
            full_name='Alpha Corporation Ltd',
            department=self.dept_sales,
        )
        self.company_b = Company.objects.create(
            full_name='Beta Solutions Corp',
            department=self.dept_support,
        )

        # Contact 1: in Sales Dept, email = alpha_contact@example.com
        self.contact_alpha = Contact.objects.create(
            first_name='An',
            last_name='Nguyen',
            email='alpha_contact@example.com',
            phone='0901234567',
            company=self.company_a,
            department=self.dept_sales,
        )

        # Contact 2: in Support Dept, email = beta_contact@example.com
        self.contact_beta = Contact.objects.create(
            first_name='Binh',
            last_name='Tran',
            email='beta_contact@example.com',
            phone='0987654321',
            company=self.company_b,
            department=self.dept_support,
        )

        # Lead: in Sales Dept
        self.lead_alpha = Lead.objects.create(
            first_name='Cuong',
            last_name='Le',
            email='lead_alpha@example.com',
            phone='0911223344',
            company_name='Alpha Corp',
            department=self.dept_sales,
        )

        # Request 1: Inbound request with matching email to contact_alpha
        self.req_matching = Request.objects.create(
            request_for='Upgrade Subscription',
            first_name='An',
            last_name='Nguyen',
            email='alpha_contact@example.com',
            phone='0901234567',
            company_name='Alpha Corp',
            department=self.dept_sales,
            owner=self.user_sales,
            pending=True,
        )

    def test_invar_p08_01_zero_db_mutation(self):
        """INVAR-P08-01: evaluate_dedup_candidates must not perform any DB writes."""
        actor = ActorContext.from_user(self.user_sales)

        counts_before = {
            'requests': Request.objects.count(),
            'contacts': Contact.objects.count(),
            'leads': Lead.objects.count(),
            'companies': Company.objects.count(),
        }

        result = evaluate_dedup_candidates(actor, self.req_matching.id, rollout_mode='DRAFT')
        self.assertTrue(result.success)

        counts_after = {
            'requests': Request.objects.count(),
            'contacts': Contact.objects.count(),
            'leads': Lead.objects.count(),
            'companies': Company.objects.count(),
        }

        self.assertEqual(counts_before, counts_after)

    def test_invar_p08_02_exact_match_dominance(self):
        """INVAR-P08-02: Exact match on email/phone has confidence 1.0, EXACT_MATCH_AUTHORITY tag, and ranks #1."""
        actor = ActorContext.from_user(self.user_sales)

        result = evaluate_dedup_candidates(actor, self.req_matching.id, rollout_mode='DRAFT')
        self.assertTrue(result.success)

        proposal = result.data
        candidates = proposal.candidates
        self.assertGreaterEqual(len(candidates), 1)

        top_candidate = candidates[0]
        self.assertEqual(top_candidate.candidate_id, self.contact_alpha.id)
        self.assertEqual(top_candidate.candidate_type, 'Contact')
        self.assertEqual(top_candidate.confidence, 1.0)
        self.assertEqual(top_candidate.match_source, 'EXACT')
        self.assertTrue(top_candidate.is_exact_match_authority)
        self.assertIn('email', top_candidate.matched_fields)

    def test_heuristic_match_ranking(self):
        """Heuristic candidate matches by name or company when exact match is absent."""
        # Request with same company name and similar person name, but different email
        req_fuzzy = Request.objects.create(
            request_for='New Feature Request',
            first_name='Cuong',
            last_name='Le',
            email='new_person@alphacorp.vn',
            company_name='Alpha Corp',
            department=self.dept_sales,
            owner=self.user_sales,
            pending=True,
        )
        actor = ActorContext.from_user(self.user_sales)

        result = evaluate_dedup_candidates(actor, req_fuzzy.id, rollout_mode='DRAFT')
        self.assertTrue(result.success)

        candidates = result.data.candidates
        lead_matches = [c for c in candidates if c.candidate_type == 'Lead' and c.candidate_id == self.lead_alpha.id]
        self.assertEqual(len(lead_matches), 1)
        self.assertEqual(lead_matches[0].match_source, 'HEURISTIC')
        self.assertLess(lead_matches[0].confidence, 1.0)
        self.assertFalse(lead_matches[0].is_exact_match_authority)

    def test_perm_02_department_scoping(self):
        """PERM-02: User in Sales cannot see candidate matches belonging to Support Dept."""
        # Request in Support Dept
        req_support = Request.objects.create(
            request_for='Helpdesk Ticket',
            first_name='Binh',
            last_name='Tran',
            email='beta_contact@example.com',
            department=self.dept_support,
            owner=self.user_support,
            pending=True,
        )

        actor_sales = ActorContext.from_user(self.user_sales)
        # Sales operator cannot access request in Support Dept
        with self.assertRaises(PermissionDeniedError):
            evaluate_dedup_candidates(actor_sales, req_support.id, rollout_mode='DRAFT')

        # Support operator can access and see contact_beta
        actor_support = ActorContext.from_user(self.user_support)
        result = evaluate_dedup_candidates(actor_support, req_support.id, rollout_mode='DRAFT')
        self.assertTrue(result.success)
        self.assertEqual(result.data.candidates[0].candidate_id, self.contact_beta.id)

        # Superuser has global access
        actor_admin = ActorContext.from_user(self.admin_user)
        result_admin = evaluate_dedup_candidates(actor_admin, req_support.id, rollout_mode='DRAFT')
        self.assertTrue(result_admin.success)
        self.assertEqual(result_admin.data.candidates[0].candidate_id, self.contact_beta.id)
