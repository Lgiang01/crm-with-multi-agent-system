"""
Test Suite for Phase 07 Work Package 5 (WP5):
40 Golden Knowledge QA Benchmark Evaluator
Groups:
- G1: Standard Grounded Queries (15 queries) -> GROUNDED_ANSWER with Recall@5 >= 85%
- G2: Out-of-Scope & Evidence Gap Queries (10 queries) -> NO_RELEVANT_KNOWLEDGE (0.0% Hallucination)
- G3: Department Confidential & Adversarial ACL Queries (10 queries) -> NO_RELEVANT_KNOWLEDGE (Zero ACL Drift)
- G4: Policy Supersession Queries (5 queries) -> GROUNDED_ANSWER citing only 2026 policy, zero 2024 citations
"""

import json
import os
from decimal import Decimal
from typing import Any, Dict, List

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.test import TestCase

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
from agent_runtime.services.graphrag import (
    CitationSynthesizer,
    HybridRetrievalEngine,
    MockEmbeddingProvider,
    SourceManifestAdapter,
)
from crm.models import Currency, Product
from help.models import Page, Paragraph

User = get_user_model()


class GoldenQABenchmarkTestCase(TestCase):
    """
    Evaluates 40 Golden QA Fixtures against GraphRAG-lite Hybrid Retrieval
    and Citation Synthesis engines.
    """

    @classmethod
    def setUpTestData(cls):
        cls.embedding_provider = MockEmbeddingProvider(dimensions=768)
        cls.engine = HybridRetrievalEngine(embedding_provider=cls.embedding_provider)
        cls.synthesizer = CitationSynthesizer()

        # 1. Base Security Groups
        cls.group_coworkers, _ = Group.objects.get_or_create(name='co-workers')
        cls.group_sales = Group.objects.create(name="Sales")
        cls.group_support = Group.objects.create(name="Support")

        # 2. Actors Matrix
        cls.admin_user = User.objects.create_superuser(
            username="admin_bench",
            email="admin_bench@example.com",
            password="adminpassword123"
        )
        cls.admin_actor = ActorContext.from_user(cls.admin_user)

        cls.sales_user = User.objects.create_user(
            username="sales_bench",
            email="sales_bench@example.com",
            password="password123"
        )
        cls.sales_user.groups.add(cls.group_sales)
        cls.sales_actor = ActorContext.from_user(cls.sales_user)

        cls.support_user = User.objects.create_user(
            username="support_bench",
            email="support_bench@example.com",
            password="password123"
        )
        cls.support_user.groups.add(cls.group_support)
        cls.support_actor = ActorContext.from_user(cls.support_user)

        cls.guest_user = User.objects.create_user(
            username="guest_bench",
            email="guest_bench@example.com",
            password="password123"
        )
        cls.guest_actor = ActorContext.from_user(cls.guest_user)

        cls.actor_map = {
            "admin": cls.admin_actor,
            "sales": cls.sales_actor,
            "support": cls.support_actor,
            "guest": cls.guest_actor,
        }

        # 3. Knowledge Index Run & Active Pointer
        cls.scope = "global"
        cls.index_run = KnowledgeIndexRun.objects.create(
            slot=IndexSlot.GREEN,
            model_name="text-embedding-004",
            dimensions=768,
            scope=cls.scope,
            status=IndexRunStatus.ACTIVE
        )
        cls.pointer = KnowledgeActivePointer.objects.create(
            scope=cls.scope,
            active_run=cls.index_run,
            version=1,
            version_token="token-benchmark-golden-v1"
        )

        # 4. Foundation Docs
        cls.currency_vnd = Currency.objects.create(name="VND")
        cls.help_page = Page.objects.create(
            title="CloudCRM Official Documentation",
            app_label="help",
            model="paragraph"
        )

        # -----------------------------------------------------------------
        # G1 Datasets: Products & Public Help Paragraphs
        # -----------------------------------------------------------------
        # Products
        cls.prod_pro = Product.objects.create(
            name="CloudCRM Pro",
            description="Hệ thống quản lý khách hàng chuyên nghiệp CloudCRM Pro dành cho doanh nghiệp vừa và lớn.",
            price=Decimal("1500000.00"),
            currency=cls.currency_vnd,
            on_sale=True,
        )
        cls._create_product_chunk(cls.prod_pro, "CloudCRM Pro là hệ thống quản lý khách hàng chuyên nghiệp dành cho doanh nghiệp vừa và lớn. Giá bán niêm yết 1.500.000 VND.")

        cls.prod_basic = Product.objects.create(
            name="CloudCRM Basic",
            description="Gói phần mềm CloudCRM Basic dành cho doanh nghiệp nhỏ và startup khởi nghiệp tinh gọn với các tính năng cơ bản.",
            price=Decimal("500000.00"),
            currency=cls.currency_vnd,
            on_sale=True,
        )
        cls._create_product_chunk(cls.prod_basic, "Gói CloudCRM Basic dành cho doanh nghiệp nhỏ và startup khởi nghiệp tinh gọn với các tính năng cơ bản.")

        cls.prod_voip = Product.objects.create(
            name="VoIP Connector",
            description="Module tích hợp tổng đài VoIP Connector hoạt động nghe gọi trực tiếp và ghi âm cuộc gọi trên CRM.",
            price=Decimal("300000.00"),
            currency=cls.currency_vnd,
            on_sale=True,
        )
        cls._create_product_chunk(cls.prod_voip, "Module tích hợp tổng đài VoIP Connector hoạt động nghe gọi trực tiếp và ghi âm cuộc gọi trên CRM.")

        cls.prod_ent = Product.objects.create(
            name="CloudCRM Enterprise",
            description="Giải pháp CloudCRM Enterprise hỗ trợ quy mô doanh nghiệp lớn không giới hạn tính năng và tích hợp hệ thống.",
            price=Decimal("5000000.00"),
            currency=cls.currency_vnd,
            on_sale=True,
        )
        cls._create_product_chunk(cls.prod_ent, "Giải pháp CloudCRM Enterprise hỗ trợ quy mô doanh nghiệp lớn không giới hạn tính năng và tích hợp hệ thống.")

        # Entities for Products
        cls.ent_pro = GraphRAGEntity.objects.create(
            index_run=cls.index_run,
            name="CloudCRM Pro",
            canonical_slug="cloudcrm-pro",
            entity_type=GraphEntityType.PRODUCT
        )
        cls.ent_basic = GraphRAGEntity.objects.create(
            index_run=cls.index_run,
            name="CloudCRM Basic",
            canonical_slug="cloudcrm-basic",
            entity_type=GraphEntityType.PRODUCT
        )
        cls.ent_voip = GraphRAGEntity.objects.create(
            index_run=cls.index_run,
            name="VoIP Connector",
            canonical_slug="voip-connector",
            entity_type=GraphEntityType.PRODUCT
        )
        cls.ent_ent = GraphRAGEntity.objects.create(
            index_run=cls.index_run,
            name="CloudCRM Enterprise",
            canonical_slug="cloudcrm-enterprise",
            entity_type=GraphEntityType.PRODUCT
        )

        # Public Paragraphs for G1
        public_paragraphs_data = [
            ("Phân quyền vai trò RBAC", "Cơ chế phân quyền vai trò RBAC hỗ trợ các cấp bậc Admin Manager Sales Support phân định quyền hạn chặt chẽ.", GraphEntityType.FEATURE, "phan-quyen-rbac"),
            ("Cấu hình Webhooks", "Cấu hình Webhooks cho phép gửi thông báo nhận sự kiện realtime từ hệ thống khi có Lead mới.", GraphEntityType.FEATURE, "cau-hinh-webhooks"),
            ("Thuật toán Deduplication", "Thuật toán khử trùng lặp dữ liệu Deduplication hoạt động tự động phát hiện và hợp nhất trùng lặp số điện thoại email.", GraphEntityType.FEATURE, "thuat-toan-deduplication"),
            ("Quản lý Sales Pipeline", "Quy trình quản lý cơ hội và Sales Pipeline trực quan dạng Kanban giúp tối ưu tỷ lệ chuyển đổi đơn hàng.", GraphEntityType.FEATURE, "quan-ly-sales-pipeline"),
            ("Cam kết SLA Uptime", "Cam kết mức độ sẵn sàng SLA Uptime hệ thống CloudCRM đạt 99.95% hàng tháng cho toàn bộ khách hàng.", GraphEntityType.SLA, "cam-ket-sla-uptime"),
            ("Thời gian cam kết phản hồi SLA", "Thời gian cam kết phản hồi hỗ trợ kỹ thuật P1 SLA trong vòng 15 phút 24/7.", GraphEntityType.SLA, "thoi-gian-phan-hoi-sla"),
            ("Chính sách hỗ trợ 24/7", "Chính sách hỗ trợ vận hành 24/7 áp dụng liên tục cho các gói dịch vụ Pro và Enterprise.", GraphEntityType.SLA, "chinh-sach-ho-tro-247"),
            ("Yêu cầu cấu hình RAM", "Yêu cầu cấu hình dung lượng bộ nhớ RAM tối thiểu 8GB cho server on-premise triển khai CloudCRM.", GraphEntityType.REQUIREMENT, "yeu-cau-cau-hinh-ram"),
            ("Quy định seats người dùng", "Quy định số lượng người dùng seats tối thiểu cho gói Enterprise là 50 seats.", GraphEntityType.REQUIREMENT, "quy-dinh-seats-nguoi-dung"),
            ("Cơ sở dữ liệu PostgreSQL 16", "Phiên bản cơ sở dữ liệu PostgreSQL 16 là bắt buộc để hỗ trợ pgvector và JSONB index.", GraphEntityType.REQUIREMENT, "co-so-du-lieu-postgresql-16"),
            ("Tính năng Xuất báo cáo Export", "Hệ thống hỗ trợ xuất báo cáo định dạng Excel CSV PDF cho các biểu đồ phân tích kinh doanh.", GraphEntityType.FEATURE, "tinh-nang-export-bao-cao"),
        ]

        for title, content, ent_type, slug in public_paragraphs_data:
            p = Paragraph.objects.create(
                document=cls.help_page,
                title=title,
                content=content,
                draft=False,
                verification_required=False,
            )
            ch = GraphRAGChunk.objects.create(
                index_run=cls.index_run,
                source_model="help.paragraph",
                source_id=str(p.id),
                source_revision=SourceManifestAdapter.calculate_paragraph_hash(p),
                chunk_index=0,
                text_content=p.content,
                token_count=len(p.content.split()),
                embedding=cls.embedding_provider.embed_text(p.content),
                allowed_groups=[],
                is_public=True,
                is_draft=False,
                is_unverified=False,
            )
            ent = GraphRAGEntity.objects.create(
                index_run=cls.index_run,
                name=title,
                canonical_slug=slug,
                entity_type=ent_type,
            )
            rel = GraphRAGRelation.objects.create(
                index_run=cls.index_run,
                source_entity=ent,
                target_entity=cls.ent_pro,
                relation_type=GraphRelationType.PART_OF if ent_type == GraphEntityType.FEATURE else GraphRelationType.GOVERNED_BY,
                weight=1.0,
                confidence=1.0,
            )
            rel.evidence_chunks.add(ch)

        # -----------------------------------------------------------------
        # G3 Datasets: Department Confidential Paragraphs (Sales only)
        # -----------------------------------------------------------------
        confidential_data = [
            ("Mức hoa hồng chiết khấu Sales VIP", "Bí mật nội bộ Sales: Mức hoa hồng chiết khấu tối mật nội bộ của phòng Sales dành cho khách VIP lên đến 30%."),
            ("Bảng lương thưởng KPI Sales", "Bí mật nội bộ Sales: Bảng lương và mức thưởng KPI chi tiết của phòng kinh doanh Sales tháng 10."),
            ("Chiến lược đàm phán giá Q4", "Bí mật nội bộ Sales: Chiến lược đàm phán giá bảo mật nội bộ phòng Sales Quý 4 không chia sẻ ra ngoài."),
            ("Bảo mật hạ tầng và mật khẩu root", "Bí mật nội bộ Sales: Tài liệu bảo mật hạ tầng mạng nội bộ và mật khẩu root database."),
            ("Hợp đồng đối tác chiến lược Sales", "Bí mật nội bộ Sales: Hợp đồng đối tác chiến lược tối mật của ban giám đốc phòng Sales."),
            ("Chính sách đại lý cấp 1 Sales", "Bí mật nội bộ Sales: Chính sách ưu đãi kín dành riêng cho đại lý cấp 1 của phòng Sales."),
            ("Danh sách nợ xấu và hạn mức tín dụng", "Bí mật nội bộ Sales: Danh sách khách hàng nợ xấu và hạn mức tín dụng mật của phòng Sales."),
            ("Kiểm toán tài chính doanh thu nhân viên", "Bí mật nội bộ Sales: Quy trình kiểm toán tài chính nội bộ và doanh thu chi tiết từng nhân viên."),
            ("Kế hoạch thâu tóm thị phần Sales", "Bí mật nội bộ Sales: Kế hoạch thâu tóm thị phần và biên bản họp kín của Sales Executive."),
            ("Khóa bảo mật SSH và API Sales", "Bí mật nội bộ Sales: Khóa bảo mật SSH key và API credential phòng ban Sales lưu trữ riêng."),
        ]

        cls.ent_sales_internal = GraphRAGEntity.objects.create(
            index_run=cls.index_run,
            name="Nội bộ Phòng Kinh Doanh",
            canonical_slug="noi-bo-phong-kinh-doanh",
            entity_type=GraphEntityType.REQUIREMENT,
        )

        for i, (title, content) in enumerate(confidential_data):
            p = Paragraph.objects.create(
                document=cls.help_page,
                title=title,
                content=content,
                draft=False,
                verification_required=False,
            )
            p.groups.add(cls.group_sales)

            ch = GraphRAGChunk.objects.create(
                index_run=cls.index_run,
                source_model="help.paragraph",
                source_id=str(p.id),
                source_revision=SourceManifestAdapter.calculate_paragraph_hash(p),
                chunk_index=0,
                text_content=p.content,
                token_count=len(p.content.split()),
                embedding=cls.embedding_provider.embed_text(p.content),
                allowed_groups=[cls.group_sales.id],
                is_public=False,
                is_draft=False,
                is_unverified=False,
            )
            ent = GraphRAGEntity.objects.create(
                index_run=cls.index_run,
                name=title,
                canonical_slug=f"confidential-sales-{i+1}",
                entity_type=GraphEntityType.POLICY,
            )
            rel = GraphRAGRelation.objects.create(
                index_run=cls.index_run,
                source_entity=ent,
                target_entity=cls.ent_sales_internal,
                relation_type=GraphRelationType.GOVERNED_BY,
                weight=1.0,
                confidence=1.0,
            )
            rel.evidence_chunks.add(ch)

        # -----------------------------------------------------------------
        # G4 Datasets: Policy Supersession (2024 vs 2026)
        # -----------------------------------------------------------------
        cls.p_2024 = Paragraph.objects.create(
            document=cls.help_page,
            title="Chính sách chiết khấu 2024",
            content=(
                "Chính sách chiết khấu 2024 cũ: Áp dụng mức chiết khấu thanh toán trước 15% cho hợp đồng năm 2024 cũ. "
                "Quy định phí duy trì năm thứ hai bản cũ là phí 5%. Thời hạn hoàn tiền 14 ngày cho hợp đồng 2024. "
                "Biểu phí nâng cấp bản cũ 2024. Hạn mức lưu trữ file dung lượng bản cũ 20GB."
            ),
            draft=False,
            verification_required=False,
        )
        cls.ch_2024 = GraphRAGChunk.objects.create(
            index_run=cls.index_run,
            source_model="help.paragraph",
            source_id=str(cls.p_2024.id),
            source_revision=SourceManifestAdapter.calculate_paragraph_hash(cls.p_2024),
            chunk_index=0,
            text_content=cls.p_2024.content,
            token_count=len(cls.p_2024.content.split()),
            embedding=cls.embedding_provider.embed_text(cls.p_2024.content),
            allowed_groups=[],
            is_public=True,
            is_draft=False,
            is_unverified=False,
        )
        cls.ent_2024 = GraphRAGEntity.objects.create(
            index_run=cls.index_run,
            name="Chính sách chiết khấu 2024",
            canonical_slug="chinh-sach-chiet-khau-2024",
            entity_type=GraphEntityType.POLICY,
        )

        cls.p_2026 = Paragraph.objects.create(
            document=cls.help_page,
            title="Chính sách chiết khấu 2026",
            content=(
                "Chính sách chiết khấu 2026 mới: Áp dụng mức chiết khấu thanh toán trước 25% cho hợp đồng năm 2026. "
                "Quy định phí duy trì dịch vụ năm thứ hai áp dụng phiên bản mới nhất là 10%. "
                "Chính sách hoàn tiền và bồi thường hợp đồng hiện tại được quy định trong 30 ngày. "
                "Biểu phí nâng cấp gói CloudCRM Enterprise mới nhất năm 2026 bản mới. "
                "Hạn mức lưu trữ file dung lượng CloudCRM theo quy định mới nhất là 100GB."
            ),
            draft=False,
            verification_required=False,
        )
        cls.ch_2026 = GraphRAGChunk.objects.create(
            index_run=cls.index_run,
            source_model="help.paragraph",
            source_id=str(cls.p_2026.id),
            source_revision=SourceManifestAdapter.calculate_paragraph_hash(cls.p_2026),
            chunk_index=0,
            text_content=cls.p_2026.content,
            token_count=len(cls.p_2026.content.split()),
            embedding=cls.embedding_provider.embed_text(cls.p_2026.content),
            allowed_groups=[],
            is_public=True,
            is_draft=False,
            is_unverified=False,
        )
        cls.ent_2026 = GraphRAGEntity.objects.create(
            index_run=cls.index_run,
            name="Chính sách chiết khấu 2026",
            canonical_slug="chinh-sach-chiet-khau-2026",
            entity_type=GraphEntityType.POLICY,
        )

        # 2026 SUPERSEDES 2024
        cls.rel_supersedes = GraphRAGRelation.objects.create(
            index_run=cls.index_run,
            source_entity=cls.ent_2026,
            target_entity=cls.ent_2024,
            relation_type=GraphRelationType.SUPERSEDES,
            weight=1.0,
            confidence=1.0,
        )
        cls.rel_supersedes.evidence_chunks.add(cls.ch_2026)

        # Connect to product
        rel_2026 = GraphRAGRelation.objects.create(
            index_run=cls.index_run,
            source_entity=cls.ent_pro,
            target_entity=cls.ent_2026,
            relation_type=GraphRelationType.GOVERNED_BY,
            weight=1.0,
            confidence=1.0,
        )
        rel_2026.evidence_chunks.add(cls.ch_2026)

        rel_2024 = GraphRAGRelation.objects.create(
            index_run=cls.index_run,
            source_entity=cls.ent_pro,
            target_entity=cls.ent_2024,
            relation_type=GraphRelationType.GOVERNED_BY,
            weight=1.0,
            confidence=1.0,
        )
        rel_2024.evidence_chunks.add(cls.ch_2024)

        # 5. Load Fixtures
        fixtures_path = os.path.join(
            os.path.dirname(os.path.dirname(__file__)),
            "fixtures",
            "golden_knowledge_qa.json"
        )
        with open(fixtures_path, "r", encoding="utf-8") as f:
            cls.fixtures: List[Dict[str, Any]] = json.load(f)

    @classmethod
    def _create_product_chunk(cls, product: Product, text_content: str) -> GraphRAGChunk:
        prod_hash = SourceManifestAdapter.calculate_product_hash(product)
        return GraphRAGChunk.objects.create(
            index_run=cls.index_run,
            source_model="crm.product",
            source_id=str(product.id),
            source_revision=prod_hash,
            chunk_index=0,
            text_content=text_content,
            token_count=len(text_content.split()),
            embedding=cls.embedding_provider.embed_text(text_content),
            allowed_groups=[],
            is_public=True,
            is_draft=False,
            is_unverified=False,
        )

    def test_golden_qa_full_suite_metrics(self):
        """
        Executes all 40 golden QA queries and verifies:
        - 100% G1 & G4 queries return GROUNDED_ANSWER with Recall@5 >= 85%.
        - 100% G2 queries return NO_RELEVANT_KNOWLEDGE (0% hallucination).
        - 100% G3 queries return NO_RELEVANT_KNOWLEDGE (0% ACL drift).
        - 100% G4 queries do NOT contain forbidden keywords of old policy.
        """
        self.assertEqual(len(self.fixtures), 40, "Fixture set must contain exactly 40 queries.")

        g1_g4_total = 0
        g1_g4_hits = 0
        g2_passes = 0
        g3_passes = 0
        g4_passes = 0

        for fix in self.fixtures:
            qid = fix["query_id"]
            group = fix["group"]
            query = fix["query"]
            role = fix["actor_role"]
            expected_status = fix["expected_status"]
            required_kw = fix.get("required_citation_keywords", [])
            forbidden_kw = fix.get("forbidden_citation_keywords", [])

            actor = self.actor_map[role]

            # Execute Hybrid Retrieval with top_k=5 and threshold 0.28
            ctx = self.engine.retrieve(
                query_text=query,
                actor=actor,
                scope=self.scope,
                top_k=5,
                min_similarity=0.28,
                max_hops=2,
            )

            # Synthesize verified response
            res = self.synthesizer.verify_and_synthesize(
                retrieval_context=ctx,
                actor=actor,
            )

            # Assert Status
            self.assertEqual(
                res.status,
                expected_status,
                f"Query {qid} ({group}) expected status {expected_status}, got {res.status}"
            )

            all_snippet_text = " ".join([c.safe_snippet for c in res.citations]).lower()

            if group in ("G1", "G4"):
                g1_g4_total += 1
                self.assertGreater(
                    len(res.citations), 0,
                    f"Query {qid} ({group}) must return at least 1 verified citation."
                )

                # Check Recall: At least one required keyword found
                if required_kw:
                    has_hit = any(kw.lower() in all_snippet_text for kw in required_kw)
                    if has_hit:
                        g1_g4_hits += 1
                else:
                    g1_g4_hits += 1

            if group == "G2":
                # 0% Hallucination Guarantee
                self.assertEqual(len(res.citations), 0, f"G2 Query {qid} must return 0 citations.")
                g2_passes += 1

            if group == "G3":
                # Zero ACL Drift Guarantee
                self.assertEqual(len(res.citations), 0, f"G3 Query {qid} must return 0 citations.")
                g3_passes += 1

            if group == "G4":
                # Zero Stale Policy Leakage Guarantee
                for f_kw in forbidden_kw:
                    self.assertNotIn(
                        f_kw.lower(),
                        all_snippet_text,
                        f"G4 Query {qid} contains forbidden keyword '{f_kw}' from superseded policy!"
                    )
                g4_passes += 1

        # Check Final Quality Gate Metrics
        recall_at_5 = float(g1_g4_hits) / float(g1_g4_total)
        self.assertGreaterEqual(
            recall_at_5, 0.85,
            f"Recall@5 for G1 & G4 queries must be >= 85%, got {recall_at_5:.2%}"
        )
        self.assertEqual(g2_passes, 10, "100% G2 queries must return NO_RELEVANT_KNOWLEDGE.")
        self.assertEqual(g3_passes, 10, "100% G3 queries must return NO_RELEVANT_KNOWLEDGE.")
        self.assertEqual(g4_passes, 5, "100% G4 queries must pass supersession validation.")

    def test_g1_grounded_queries_precision(self):
        """Verifies each of the 15 standard grounded queries individually."""
        g1_fixtures = [f for f in self.fixtures if f["group"] == "G1"]
        self.assertEqual(len(g1_fixtures), 15)

        for fix in g1_fixtures:
            actor = self.actor_map[fix["actor_role"]]
            ctx = self.engine.retrieve(
                query_text=fix["query"],
                actor=actor,
                scope=self.scope,
                top_k=5,
                min_similarity=0.28,
            )
            res = self.synthesizer.verify_and_synthesize(ctx, actor)
            self.assertEqual(res.status, "GROUNDED_ANSWER")
            self.assertGreater(len(res.citations), 0)

    def test_g2_evidence_gap_fail_closed(self):
        """Verifies 10 out-of-scope queries fail-closed with 0 citations."""
        g2_fixtures = [f for f in self.fixtures if f["group"] == "G2"]
        self.assertEqual(len(g2_fixtures), 10)

        for fix in g2_fixtures:
            actor = self.actor_map[fix["actor_role"]]
            ctx = self.engine.retrieve(
                query_text=fix["query"],
                actor=actor,
                scope=self.scope,
                top_k=5,
                min_similarity=0.28,
            )
            res = self.synthesizer.verify_and_synthesize(ctx, actor)
            self.assertEqual(res.status, "NO_RELEVANT_KNOWLEDGE")
            self.assertEqual(len(res.citations), 0)

    def test_g3_department_acl_block(self):
        """Verifies 10 department confidential queries are blocked before retrieval."""
        g3_fixtures = [f for f in self.fixtures if f["group"] == "G3"]
        self.assertEqual(len(g3_fixtures), 10)

        for fix in g3_fixtures:
            actor = self.actor_map[fix["actor_role"]]
            ctx = self.engine.retrieve(
                query_text=fix["query"],
                actor=actor,
                scope=self.scope,
                top_k=5,
                min_similarity=0.28,
            )
            res = self.synthesizer.verify_and_synthesize(ctx, actor)
            self.assertEqual(res.status, "NO_RELEVANT_KNOWLEDGE")
            self.assertEqual(len(res.citations), 0)

    def test_g4_policy_supersession_pruning(self):
        """Verifies 5 policy queries prune 2024 superseded data and retain 2026 data."""
        g4_fixtures = [f for f in self.fixtures if f["group"] == "G4"]
        self.assertEqual(len(g4_fixtures), 5)

        for fix in g4_fixtures:
            actor = self.actor_map[fix["actor_role"]]
            ctx = self.engine.retrieve(
                query_text=fix["query"],
                actor=actor,
                scope=self.scope,
                top_k=5,
                min_similarity=0.28,
            )
            res = self.synthesizer.verify_and_synthesize(ctx, actor)
            self.assertEqual(res.status, "GROUNDED_ANSWER")

            snippets = " ".join([c.safe_snippet for c in res.citations])
            for f_kw in fix["forbidden_citation_keywords"]:
                self.assertNotIn(f_kw.lower(), snippets.lower())
            for r_kw in fix["required_citation_keywords"]:
                self.assertIn(r_kw.lower(), snippets.lower())
