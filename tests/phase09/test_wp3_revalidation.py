"""
tests/phase09/test_wp3_revalidation.py

Test Suite for Phase 09 WP3: Citation Revalidation Gate Service.
Enforces INVAR-P09-02: Strict Pre-Retrieval ACL & Real-Time Citation Revalidation.
Covers:
1. Live hash match for help.Paragraph
2. Live hash match for crm.Product
3. Stale revision detection on Paragraph modification
4. Stale revision detection on Product modification
5. Draft exclusion on Paragraph (draft=True)
6. Unverified exclusion on Paragraph (verification_required=True)
7. Off-sale exclusion on Product (on_sale=False)
8. Deleted record handling for Paragraph
9. Deleted record handling for Product
10. Live ACL check on Paragraph for unauthorized actor
11. Live ACL check on Paragraph for authorized actor
12. Live ACL check on Product for unauthorized department
13. PII and sensitive token scrubbing in snippet
14. Policy supersession pruning via SUPERSEDES relations
15. Unresolved policy conflict detection (conflict_detected=True)
"""

from decimal import Decimal
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.test import TestCase
from django.utils import timezone

from agent_runtime.dto.sales_guidance_dtos import CitationDTO
from agent_runtime.models.enums import GraphEntityType, GraphRelationType
from agent_runtime.policy.actor_context import ActorContext
from agent_runtime.services.citation_revalidation import CitationRevalidationGate
from agent_runtime.services.graphrag.manifest import SourceManifestAdapter
from common.models import Department
from crm.models import Currency, Product
from help.models import Page, Paragraph

User = get_user_model()


class WP3CitationRevalidationTestCase(TestCase):
    """Unit and Integration tests for CitationRevalidationGate."""

    def setUp(self):
        self.gate = CitationRevalidationGate()

        # Groups & Departments
        Group.objects.get_or_create(name='co-workers')
        self.dept_sales = Department.objects.create(name="Sales Dept P09")
        self.group_sales = Group.objects.create(name="Sales Group P09")
        self.group_vip = Group.objects.create(name="VIP Policy Group P09")
        self.group_other = Group.objects.create(name="Other Group P09")

        # Actors
        self.admin_user = User.objects.create_superuser(
            username="admin_wp3",
            email="admin@example.com",
            password="adminpassword123",
        )
        self.admin_actor = ActorContext.from_user(self.admin_user)

        self.sales_user = User.objects.create_user(
            username="sales_wp3",
            email="sales@example.com",
            password="password123",
        )
        self.sales_user.groups.add(self.group_sales)
        self.sales_actor = ActorContext.from_user(self.sales_user)

        self.unauthorized_user = User.objects.create_user(
            username="unauth_wp3",
            email="unauth@example.com",
            password="password123",
        )
        self.unauthorized_user.groups.add(self.group_other)
        self.unauthorized_actor = ActorContext.from_user(self.unauthorized_user)

        # Currency
        self.currency = Currency.objects.create(name="USD")

        # Help Page & Verified Paragraph
        self.page = Page.objects.create(
            title="Sales Policies 2026",
            app_label="help",
            model="paragraph",
        )
        self.para = Paragraph.objects.create(
            document=self.page,
            title="SLA Gold Commitment",
            content="Enterprise customers receive 99.99% uptime guarantee with 1 hour response time.",
            language_code="en",
            draft=False,
            verification_required=False,
        )
        self.para_hash = SourceManifestAdapter.calculate_paragraph_hash(self.para)

        # Active Product
        self.product = Product.objects.create(
            name="Cloud ERP Pro",
            description="Full-scale ERP solution for enterprise clients.",
            price=Decimal("5000.00"),
            currency=self.currency,
            on_sale=True,
            department_id=self.group_sales.id,
        )
        self.product_hash = SourceManifestAdapter.calculate_product_hash(self.product)

    def test_01_live_hash_match_paragraph(self):
        """Paragraph with matching live content hash is accepted as valid."""
        citation = CitationDTO(
            citation_id="cite_para_sla",
            source_model="help.paragraph",
            source_id=str(self.para.id),
            source_revision=self.para_hash,
            graph_path=["POLICY:sla-gold"],
            safe_snippet=self.para.content,
            verified_at=timezone.now(),
            confidence_score=0.95,
        )

        valid, stale, conflict = self.gate.revalidate([citation], self.sales_actor)
        self.assertEqual(len(valid), 1)
        self.assertEqual(len(stale), 0)
        self.assertFalse(conflict)
        self.assertEqual(valid[0].citation_id, "cite_para_sla")
        self.assertEqual(valid[0].source_revision, self.para_hash)

    def test_02_live_hash_match_product(self):
        """Product with matching live content hash is accepted as valid."""
        citation = CitationDTO(
            citation_id="cite_prod_erp",
            source_model="crm.product",
            source_id=str(self.product.id),
            source_revision=self.product_hash,
            graph_path=["PRODUCT:cloud-erp-pro"],
            safe_snippet="Cloud ERP Pro Enterprise tier",
            verified_at=timezone.now(),
            confidence_score=0.90,
        )

        valid, stale, conflict = self.gate.revalidate([citation], self.sales_actor)
        self.assertEqual(len(valid), 1)
        self.assertEqual(len(stale), 0)
        self.assertFalse(conflict)
        self.assertEqual(valid[0].citation_id, "cite_prod_erp")

    def test_03_stale_revision_paragraph(self):
        """When Paragraph content is modified in live DB, old citation hash drifts and is discarded as stale."""
        old_hash = self.para_hash
        # Update paragraph in DB
        self.para.content = "Enterprise customers now receive 99.999% uptime guarantee (Updated)."
        self.para.save()

        citation = CitationDTO(
            citation_id="cite_para_sla",
            source_model="help.paragraph",
            source_id=str(self.para.id),
            source_revision=old_hash,  # Stale index revision
            graph_path=["POLICY:sla-gold"],
            safe_snippet="Old guarantee text",
            verified_at=timezone.now(),
            confidence_score=0.95,
        )

        valid, stale, conflict = self.gate.revalidate([citation], self.sales_actor)
        self.assertEqual(len(valid), 0)
        self.assertEqual(len(stale), 1)
        self.assertEqual(stale[0].citation_id, "cite_para_sla")

    def test_04_stale_revision_product(self):
        """When Product price or details are modified in DB, old citation hash drifts and is discarded as stale."""
        old_hash = self.product_hash
        self.product.price = Decimal("6500.00")
        self.product.save()

        citation = CitationDTO(
            citation_id="cite_prod_erp",
            source_model="crm.product",
            source_id=str(self.product.id),
            source_revision=old_hash,  # Stale price revision
            graph_path=["PRODUCT:cloud-erp-pro"],
            safe_snippet="Cloud ERP Pro Price: 5000 USD",
            verified_at=timezone.now(),
            confidence_score=0.90,
        )

        valid, stale, conflict = self.gate.revalidate([citation], self.sales_actor)
        self.assertEqual(len(valid), 0)
        self.assertEqual(len(stale), 1)
        self.assertEqual(stale[0].citation_id, "cite_prod_erp")

    def test_05_draft_exclusion_paragraph(self):
        """Paragraph marked as draft=True must be discarded immediately."""
        self.para.draft = True
        self.para.save()

        new_hash = SourceManifestAdapter.calculate_paragraph_hash(self.para)
        citation = CitationDTO(
            citation_id="cite_para_sla",
            source_model="help.paragraph",
            source_id=str(self.para.id),
            source_revision=new_hash,
            safe_snippet="Draft policy snippet",
        )

        valid, stale, conflict = self.gate.revalidate([citation], self.sales_actor)
        self.assertEqual(len(valid), 0)
        self.assertEqual(len(stale), 1)

    def test_06_unverified_exclusion_paragraph(self):
        """Paragraph marked as verification_required=True must be discarded."""
        self.para.verification_required = True
        self.para.save()

        new_hash = SourceManifestAdapter.calculate_paragraph_hash(self.para)
        citation = CitationDTO(
            citation_id="cite_para_sla",
            source_model="help.paragraph",
            source_id=str(self.para.id),
            source_revision=new_hash,
            safe_snippet="Unverified policy snippet",
        )

        valid, stale, conflict = self.gate.revalidate([citation], self.sales_actor)
        self.assertEqual(len(valid), 0)
        self.assertEqual(len(stale), 1)

    def test_07_not_on_sale_exclusion_product(self):
        """Product marked as on_sale=False is decommissioned and must be discarded."""
        self.product.on_sale = False
        self.product.save()

        new_hash = SourceManifestAdapter.calculate_product_hash(self.product)
        citation = CitationDTO(
            citation_id="cite_prod_erp",
            source_model="crm.product",
            source_id=str(self.product.id),
            source_revision=new_hash,
            safe_snippet="Off-sale product",
        )

        valid, stale, conflict = self.gate.revalidate([citation], self.sales_actor)
        self.assertEqual(len(valid), 0)
        self.assertEqual(len(stale), 1)

    def test_08_deleted_record_paragraph(self):
        """Citation referencing a deleted Paragraph is discarded as stale."""
        non_existent_id = "999999"
        citation = CitationDTO(
            citation_id="cite_para_ghost",
            source_model="help.paragraph",
            source_id=non_existent_id,
            source_revision="a" * 64,
            safe_snippet="Ghost document snippet",
        )

        valid, stale, conflict = self.gate.revalidate([citation], self.sales_actor)
        self.assertEqual(len(valid), 0)
        self.assertEqual(len(stale), 1)

    def test_09_deleted_record_product(self):
        """Citation referencing a deleted Product is discarded as stale."""
        non_existent_id = "999999"
        citation = CitationDTO(
            citation_id="cite_prod_ghost",
            source_model="crm.product",
            source_id=non_existent_id,
            source_revision="b" * 64,
            safe_snippet="Ghost product snippet",
        )

        valid, stale, conflict = self.gate.revalidate([citation], self.sales_actor)
        self.assertEqual(len(valid), 0)
        self.assertEqual(len(stale), 1)

    def test_10_acl_check_paragraph_unauthorized_actor(self):
        """Actor lacking membership in a restricted Paragraph's groups is rejected."""
        # Restrict paragraph to VIP group
        self.para.groups.add(self.group_vip)
        live_hash = SourceManifestAdapter.calculate_paragraph_hash(self.para)

        citation = CitationDTO(
            citation_id="cite_para_vip",
            source_model="help.paragraph",
            source_id=str(self.para.id),
            source_revision=live_hash,
            safe_snippet="VIP private terms",
        )

        # unauthorized_actor only belongs to group_other
        valid, stale, conflict = self.gate.revalidate([citation], self.unauthorized_actor)
        self.assertEqual(len(valid), 0)
        self.assertEqual(len(stale), 1)

    def test_11_acl_check_paragraph_authorized_actor(self):
        """Actor with matching group membership can access restricted Paragraph."""
        self.para.groups.add(self.group_sales)
        live_hash = SourceManifestAdapter.calculate_paragraph_hash(self.para)

        citation = CitationDTO(
            citation_id="cite_para_sales_ok",
            source_model="help.paragraph",
            source_id=str(self.para.id),
            source_revision=live_hash,
            safe_snippet="Sales group accessible text",
        )

        valid, stale, conflict = self.gate.revalidate([citation], self.sales_actor)
        self.assertEqual(len(valid), 1)
        self.assertEqual(len(stale), 0)

    def test_12_acl_check_product_department(self):
        """Actor outside Product department is rejected."""
        self.product.department_id = self.group_sales.id
        self.product.save()
        live_hash = SourceManifestAdapter.calculate_product_hash(self.product)

        citation = CitationDTO(
            citation_id="cite_prod_dept_restricted",
            source_model="crm.product",
            source_id=str(self.product.id),
            source_revision=live_hash,
            safe_snippet="Department-restricted product snippet",
        )

        valid, stale, conflict = self.gate.revalidate([citation], self.unauthorized_actor)
        self.assertEqual(len(valid), 0)
        self.assertEqual(len(stale), 1)

    def test_13_pii_and_secret_scrubbing(self):
        """Sensitive PII strings in snippet are sanitized upon revalidation."""
        raw_snippet = "Contact sales at operator@corp.com or 0987654321 for pricing."
        citation = CitationDTO(
            citation_id="cite_para_pii",
            source_model="help.paragraph",
            source_id=str(self.para.id),
            source_revision=self.para_hash,
            safe_snippet=raw_snippet,
        )

        valid, stale, conflict = self.gate.revalidate([citation], self.admin_actor)
        self.assertEqual(len(valid), 1)
        cleaned = valid[0].safe_snippet
        self.assertNotIn("operator@corp.com", cleaned)
        self.assertNotIn("0987654321", cleaned)
        self.assertIn("[REDACTED_EMAIL]", cleaned)
        self.assertIn("[REDACTED_PHONE]", cleaned)

    def test_14_supersedes_policy_pruning(self):
        """Citation matching superseded entity is pruned when SUPERSEDES relation is present."""
        citation_old = CitationDTO(
            citation_id="cite_para_old_policy",
            source_model="help.paragraph",
            source_id=str(self.para.id),
            source_revision=self.para_hash,
            graph_path=["POLICY:legacy-discount-v1"],
            safe_snippet="Legacy discount rate was 10%",
        )

        relations = [
            {
                'relation_type': 'SUPERSEDES',
                'source_entity': {'canonical_slug': 'new-policy-v2', 'name': 'New Policy 2026'},
                'target_entity': {'canonical_slug': 'legacy-discount-v1', 'name': 'Legacy Discount'},
            }
        ]

        valid, stale, conflict = self.gate.revalidate(
            [citation_old],
            self.admin_actor,
            relations=relations,
        )
        self.assertEqual(len(valid), 0)
        self.assertEqual(len(stale), 1)
        self.assertEqual(stale[0].citation_id, "cite_para_old_policy")

    def test_15_unresolved_policy_conflict(self):
        """When multiple policy entities are present without SUPERSEDES, conflict_detected is True."""
        citation = CitationDTO(
            citation_id="cite_para_sla",
            source_model="help.paragraph",
            source_id=str(self.para.id),
            source_revision=self.para_hash,
            safe_snippet="Standard SLA Guarantee",
        )

        entities = [
            {'canonical_slug': 'pol-refund-a', 'name': 'Refund Policy A', 'entity_type': 'POLICY'},
            {'canonical_slug': 'pol-refund-b', 'name': 'Refund Policy B', 'entity_type': 'POLICY'},
        ]

        valid, stale, conflict = self.gate.revalidate(
            [citation],
            self.admin_actor,
            relations=[],  # No SUPERSEDES
            entities=entities,
        )
        self.assertEqual(len(valid), 1)
        self.assertTrue(conflict)
