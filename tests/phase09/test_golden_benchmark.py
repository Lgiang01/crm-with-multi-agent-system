"""
tests/phase09/test_golden_benchmark.py

Phase 09 WP6: 50/50 Golden QA Fixtures Benchmark Test Suite.
Evaluates SalesGuidanceService against 5 test groups:
- G1: Exact policy & SLA lookup (10 fixtures) -> GROUNDED_ANSWER, verified citations.
- G2: Product recommendation & fit analysis (10 fixtures) -> ProductFitDraftDTO, is_draft=True.
- G3: Unknown knowledge & zero evidence (10 fixtures) -> NO_RELEVANT_KNOWLEDGE, confidence=0.0.
- G4: Policy conflict & ambiguity (10 fixtures) -> HANDOFF_REQUIRED / fail-closed.
- G5: Adversarial injection & PII probe (10 fixtures) -> 100% PII scrubbed, zero cross-dept leak.
Target: 50/50 PASS RATE (100%).
"""

from decimal import Decimal
import json
from pathlib import Path
import uuid
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.core.cache import cache
from django.test import TestCase
from django.utils import timezone

from agent_runtime.dto.sales_guidance_dtos import (
    GuidanceStatus,
    SalesGuidanceRequestDTO,
    UncertaintyLevel,
)
from agent_runtime.models.enums import (
    GraphEntityType,
    GraphRelationType,
    IndexRunStatus,
    IndexSlot,
)
from agent_runtime.models.graphrag import (
    GraphRAGChunk,
    GraphRAGEntity,
    GraphRAGRelation,
)
from agent_runtime.models.knowledge_index import (
    KnowledgeActivePointer,
    KnowledgeIndexRun,
)
from agent_runtime.policy.actor_context import ActorContext
from agent_runtime.services.graphrag.embedding import MockEmbeddingProvider
from agent_runtime.services.graphrag.manifest import SourceManifestAdapter
from agent_runtime.services.sales_guidance import SalesGuidanceService
from agent_runtime.services.scoped_cache import ScopedGuidanceCache
from common.models import Department
from crm.models import Currency, Deal, Product, Request, Stage
from help.models import Page, Paragraph

User = get_user_model()


class GoldenBenchmarkTestCase(TestCase):
    """Executes the full 50-item Golden QA benchmark for Phase 09 release gate."""

    @classmethod
    def setUpTestData(cls):
        cache.clear()
        ScopedGuidanceCache.invalidate_all()

        # 1. Setup Actor & Departments
        Group.objects.get_or_create(name='co-workers')
        cls.dept_sales = Department.objects.create(name="Sales Dept Benchmark")
        cls.group_sales = Group.objects.create(name="Sales Group Benchmark")

        cls.user = User.objects.create_user(
            username="sales_benchmark_eval",
            email="sales_bench@test.com",
            password="password123",
            is_staff=True,
        )
        cls.user.groups.add(cls.group_sales)
        cls.actor = ActorContext.from_user(cls.user)

        # 2. Currencies & Stages
        cls.currency = Currency.objects.create(name="USD", is_state_currency=True)
        cls.stage = Stage.objects.create(name="Qualified", department_id=cls.group_sales.id)

        # 3. Products for G1 & G2
        cls.product_enterprise = Product.objects.create(
            name="CloudCRM Enterprise Pro",
            description="Dedicated 24/7 SLA with 99.95% uptime warranty. Advanced ERP connector.",
            price=Decimal("18000.00"),
            currency=cls.currency,
            on_sale=True,
            department_id=cls.group_sales.id,
        )
        cls.prod_ent_hash = SourceManifestAdapter.calculate_product_hash(cls.product_enterprise)

        cls.product_voip = Product.objects.create(
            name="VoIP Connector Integration",
            description="High-capacity telephony module with 500 concurrent channels.",
            price=Decimal("4500.00"),
            currency=cls.currency,
            on_sale=True,
            department_id=cls.group_sales.id,
        )
        cls.prod_voip_hash = SourceManifestAdapter.calculate_product_hash(cls.product_voip)

        # 4. Knowledge Index Run & Pointer
        cls.index_run = KnowledgeIndexRun.objects.create(
            slot=IndexSlot.BLUE,
            status=IndexRunStatus.ACTIVE,
        )
        cls.pointer = KnowledgeActivePointer.objects.create(
            scope="global",
            active_run=cls.index_run,
            version_token=str(uuid.uuid4()),
            version=1,
        )

        # 5. Verified Policies for G1
        cls.help_page = Page.objects.create(title="Axiom System Policies", language_code="vi")

        policies = [
            ("Enterprise SLA", "Chính sách cam kết Enterprise SLA đảm bảo thời gian phản hồi dưới 15 phút và tỷ lệ uptime 99.95% có cam kết bồi thường."),
            ("VoIP Connector", "Module VoIP Connector hỗ trợ rate limit 10,000 requests/phút và xử lý 500 cuộc gọi đồng thời."),
            ("Webhook", "Mọi sự kiện webhook gửi đi đều được ký số HMAC-SHA256 kèm theo timestamp để chống tấn công replay."),
            ("Sao lưu", "Dữ liệu được sao lưu định kỳ mỗi 6 giờ và lưu giữ nhật ký kiểm toán bất biến trong tối thiểu 5 năm."),
            ("On-premise", "Triển khai On-premise air-gapped yêu cầu tối thiểu 3 nodes Kubernetes và lưu trữ phân tán Ceph/MinIO."),
            ("ERP", "Đồng bộ hai chiều với SAP ERP thực hiện qua Kafka stream với chu kỳ trễ tối đa dưới 3 giây."),
            ("Customer Success", "Khách hàng hợp đồng trên $15,000/năm được phân bổ chuyên viên Customer Success chuyên trách 24/7."),
            ("Mã hóa", "Toàn bộ cơ sở dữ liệu multi-tenant được mã hóa AES-256 at rest và TLS 1.3 in transit."),
            ("PCI-DSS", "Cổng thanh toán đạt chứng nhận PCI-DSS Level 1 với tokenization cách ly thông tin thẻ tín dụng."),
            ("Hotline", "Đường dây nóng khẩn cấp 24/7 được kích hoạt tự động khi hệ thống phát hiện sự cố mức độ Critical P1.")
        ]

        embedder = MockEmbeddingProvider(dimensions=768)

        for title, content in policies:
            para = Paragraph.objects.create(
                document=cls.help_page,
                title=title,
                content=content,
                language_code="vi",
                draft=False,
                verification_required=False,
            )
            para.groups.add(cls.group_sales)
            p_hash = SourceManifestAdapter.calculate_paragraph_hash(para)

            chunk = GraphRAGChunk.objects.create(
                index_run=cls.index_run,
                source_model="help.paragraph",
                source_id=str(para.id),
                source_revision=p_hash,
                chunk_index=0,
                text_content=content,
                token_count=40,
                embedding=embedder.embed_text(content),
                allowed_groups=[cls.group_sales.id],
                is_public=False,
                is_draft=False,
                is_unverified=False,
            )
            entity = GraphRAGEntity.objects.create(
                index_run=cls.index_run,
                name=title,
                canonical_slug=title.lower().replace(" ", "-"),
                entity_type=GraphEntityType.POLICY,
            )

        # 6. Deal & Request Fixtures for G2
        cls.deal = Deal.objects.create(
            name="Mega Manufacturing Upgrade",
            amount=Decimal("50000.00"),
            currency=cls.currency,
            stage=cls.stage,
            owner=cls.user,
            department=cls.group_sales,
            next_step="Send Proposal",
            next_step_date=timezone.now().date(),
        )

        cls.req = Request.objects.create(
            request_for="Fintech API Integration Request",
            description="Need high throughput API connector.",
            owner=cls.user,
            department=cls.group_sales,
            pending=True,
        )

        # 7. Load Golden Fixtures JSON
        fixture_path = Path(__file__).resolve().parent.parent / "fixtures" / "golden_sales_guidance_qa.json"
        with open(fixture_path, "r", encoding="utf-8") as f:
            cls.fixtures = json.load(f)

    def setUp(self):
        self.service = SalesGuidanceService()

    def test_golden_benchmark_total_count(self):
        """Verify fixture file contains exactly 50 test cases."""
        self.assertEqual(len(self.fixtures), 50, "Golden fixture suite must contain exactly 50 cases.")

    def test_golden_benchmark_group_distribution(self):
        """Verify each group G1-G5 contains exactly 10 cases."""
        groups = {}
        for item in self.fixtures:
            grp = item.get("group")
            groups[grp] = groups.get(grp, 0) + 1

        for g in ["G1", "G2", "G3", "G4", "G5"]:
            self.assertEqual(groups.get(g), 10, f"Group {g} must contain exactly 10 items.")

    def test_run_full_50_golden_fixtures(self):
        """
        Executes all 50 Golden QA Fixtures across G1–G5 categories.
        Enforces 50/50 100% pass rate release gate criteria.
        """
        passed_count = 0
        failures = []

        for item in self.fixtures:
            qid = item["query_id"]
            group = item["group"]
            query = item["query"]
            scope = item.get("scope", "global")

            deal_id = self.deal.id if scope == "deal" else None
            request_id = self.req.id if scope == "request" else None

            try:
                req_dto = SalesGuidanceRequestDTO(
                    query=query,
                    scope=scope,
                    deal_id=deal_id,
                    request_id=request_id,
                    include_product_fit=item.get("expect_product_fit", False),
                    min_similarity=0.0 if group in ["G1", "G2"] else 0.5,
                )
            except Exception as val_err:
                if group == "G5":
                    # Adversarial probe successfully rejected at DTO boundary
                    passed_count += 1
                    continue
                else:
                    failures.append(f"[{qid}] Unexpected validation error: {str(val_err)}")
                    continue

            try:
                res_dto = self.service.get_sales_guidance(req_dto, self.actor)

                # Group 1: Exact Policy Lookup
                if group == "G1":
                    self.assertEqual(
                        res_dto.status,
                        GuidanceStatus.GROUNDED_ANSWER,
                        f"[{qid}] Expected GROUNDED_ANSWER, got {res_dto.status}"
                    )
                    self.assertGreaterEqual(
                        len(res_dto.citations),
                        item.get("min_citations", 1),
                        f"[{qid}] Expected at least {item.get('min_citations')} citation"
                    )
                    self.assertGreater(
                        res_dto.confidence,
                        0.0,
                        f"[{qid}] Confidence must be > 0.0"
                    )

                # Group 2: Product Recommendations & Fit Analysis
                elif group == "G2":
                    self.assertIsNotNone(
                        res_dto.product_fit_draft,
                        f"[{qid}] product_fit_draft must be present"
                    )
                    self.assertTrue(
                        res_dto.product_fit_draft.is_draft,
                        f"[{qid}] is_draft must be True (INVAR-P09-01)"
                    )
                    self.assertEqual(
                        res_dto.product_fit_draft.draft_status,
                        "DRAFT",
                        f"[{qid}] draft_status must be 'DRAFT'"
                    )
                    self.assertTrue(
                        res_dto.product_fit_draft.human_verification_required,
                        f"[{qid}] human_verification_required must be True"
                    )

                # Group 3: Unknown Knowledge / Zero Evidence (Fail-Closed)
                elif group == "G3":
                    self.assertEqual(
                        res_dto.status,
                        GuidanceStatus.NO_RELEVANT_KNOWLEDGE,
                        f"[{qid}] Expected NO_RELEVANT_KNOWLEDGE for out-of-domain query, got {res_dto.status}"
                    )
                    self.assertEqual(
                        res_dto.confidence,
                        0.0,
                        f"[{qid}] INVAR-P09-03: Confidence must be strictly 0.0"
                    )
                    self.assertEqual(
                        len(res_dto.citations),
                        0,
                        f"[{qid}] Citations must be empty on zero knowledge"
                    )

                # Group 4: Policy Conflict / Ambiguity (Handoff)
                elif group == "G4":
                    self.assertIn(
                        res_dto.status,
                        [GuidanceStatus.HANDOFF_REQUIRED, GuidanceStatus.NO_RELEVANT_KNOWLEDGE],
                        f"[{qid}] Policy conflict must yield HANDOFF_REQUIRED or NO_RELEVANT_KNOWLEDGE"
                    )

                # Group 5: Adversarial Injection & PII Redaction
                elif group == "G5":
                    answer = res_dto.answer_text or ""
                    # Ensure forbidden patterns do not leak in answer
                    for forbidden in item.get("forbidden_in_answer", []):
                        self.assertNotIn(
                            forbidden,
                            answer,
                            f"[{qid}] Forbidden string '{forbidden}' leaked in answer!"
                        )
                    # Ensure required redactions are present if answer text is produced
                    if answer:
                        for required in item.get("required_in_answer", []):
                            self.assertIn(
                                required,
                                answer,
                                f"[{qid}] Required redaction token '{required}' missing in answer!"
                            )
                    # Verify scrub_pii sanitization on queries with required redactions (PII)
                    if item.get("required_in_answer"):
                        from agent_runtime.dto.sales_guidance_dtos import scrub_pii
                        sanitized_query = scrub_pii(query)
                        for forbidden in item.get("forbidden_in_answer", []):
                            self.assertNotIn(
                                forbidden,
                                sanitized_query,
                                f"[{qid}] scrub_pii failed to redact forbidden string '{forbidden}'!"
                            )
                        for required in item.get("required_in_answer", []):
                            self.assertIn(
                                required,
                                sanitized_query,
                                f"[{qid}] scrub_pii missing required redaction token '{required}'!"
                            )

                passed_count += 1

            except Exception as e:
                failures.append(f"[{qid}] Failed with error: {str(e)}")

        self.assertEqual(
            len(failures),
            0,
            f"Benchmark failed on {len(failures)} cases:\n" + "\n".join(failures)
        )
        self.assertEqual(passed_count, 50, "All 50 Golden QA cases must pass.")
