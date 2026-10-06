"""
Test Suite for Phase 07 Work Package 4 (WP4):
- Sidecar Knowledge Agent Integration (GraphRAG-lite evidence-bound reasoning).
- CitationDTO schema validation, immutability, extra='forbid', and serialization.
- INVAR-P07-02 Fail-Closed on Evidence Gap (0.0% hallucination on missing/empty citations).
- Strict evidence-bound prompt injection and [citation_id] citation requirements.
- Transactional Outbox Signals for knowledge invalidation:
  * post_save on help.Paragraph and crm.Product (CREATE, UPDATE).
  * post_delete on help.Paragraph and crm.Product (DELETE).
  * m2m_changed on Paragraph.groups (REVOKE_ACL, UPDATE).
- Transactional Atomicity: OutboxEvent rollback when database transactions fail.
"""

import json
import uuid
from datetime import datetime, timezone as dt_timezone
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.db import transaction
from django.test import TestCase
from django.utils import timezone
from pydantic import ValidationError

from agent_runtime.ledger.idempotency import canonical_json_hash
from agent_runtime.models.enums import OutboxStatus
from agent_runtime.models.outbox_event import OutboxEvent
from crm.models import Currency, Product
from help.models import Page, Paragraph
from sidecar.graph.builder import build_reasoning_graph
from sidecar.graph.nodes import make_agent_node
from sidecar.graph.state import AgentGraphState
from sidecar.providers.mock import MockLLMProvider
from sidecar.schemas.citation import CitationDTO

User = get_user_model()


class WP4SidecarCitationDTOTestCase(TestCase):
    """Unit tests for CitationDTO schema contracts in sidecar."""

    def test_citation_dto_valid_creation(self):
        """Test valid CitationDTO instantiation with all required fields."""
        dto = CitationDTO(
            citation_id="cite_help_para_101",
            source_model="help.paragraph",
            source_id="101",
            source_revision="a" * 64,
            graph_path=["entity_cloudcrm", "rel_has_policy", "entity_refund"],
            safe_snippet="Chính sách hoàn tiền áp dụng trong vòng 30 ngày.",
            verified_at="2026-10-06T00:00:00+00:00",
        )
        self.assertEqual(dto.citation_id, "cite_help_para_101")
        self.assertEqual(dto.source_model, "help.paragraph")
        self.assertEqual(dto.source_id, "101")
        self.assertEqual(dto.source_revision, "a" * 64)
        self.assertEqual(len(dto.graph_path), 3)
        self.assertEqual(dto.safe_snippet, "Chính sách hoàn tiền áp dụng trong vòng 30 ngày.")
        self.assertEqual(dto.verified_at, "2026-10-06T00:00:00+00:00")

    def test_citation_dto_immutability_frozen(self):
        """Test that CitationDTO is frozen and cannot be mutated."""
        dto = CitationDTO(
            citation_id="cite_prod_55",
            source_model="crm.product",
            source_id="55",
            source_revision="b" * 64,
            safe_snippet="CloudCRM Starter",
            verified_at="2026-10-06T00:00:00+00:00",
        )
        with self.assertRaises(ValidationError):
            dto.citation_id = "mutated_id"

    def test_citation_dto_rejects_extra_fields(self):
        """Test that CitationDTO fails-closed when unknown extra fields are passed."""
        with self.assertRaises(ValidationError):
            CitationDTO(
                citation_id="cite_prod_55",
                source_model="crm.product",
                source_id="55",
                source_revision="b" * 64,
                safe_snippet="CloudCRM Starter",
                verified_at="2026-10-06T00:00:00+00:00",
                malicious_injected_field="attack_payload",  # extra field
            )

    def test_citation_dto_datetime_serialization_isoformat(self):
        """Test that datetime objects passed to verified_at are auto-serialized to ISO format string."""
        now_dt = datetime(2026, 10, 6, 12, 30, 0, tzinfo=dt_timezone.utc)
        dto = CitationDTO(
            citation_id="cite_dt_test",
            source_model="crm.product",
            source_id="99",
            source_revision="c" * 64,
            safe_snippet="Snippet with datetime object",
            verified_at=now_dt,
        )
        self.assertIsInstance(dto.verified_at, str)
        self.assertTrue("2026-10-06" in dto.verified_at)

    def test_citation_dto_missing_required_fields(self):
        """Test that missing required fields raises ValidationError."""
        with self.assertRaises(ValidationError):
            CitationDTO(
                citation_id="cite_incomplete",
                # missing source_model, source_id, etc.
            )


class WP4SidecarKnowledgeAgentTestCase(TestCase):
    """Unit tests for Sidecar Knowledge Agent (Agent 2) StateGraph reasoning node."""

    def test_knowledge_agent_empty_citations_returns_no_relevant_knowledge(self):
        """
        INVAR-P07-02: Fail-Closed on Evidence Gap.
        When citations list is empty, return exact NO_RELEVANT_KNOWLEDGE text with 0 proposals.
        """
        provider = MockLLMProvider()
        node = make_agent_node("KNOWLEDGE_RETRIEVAL", provider)
        state: AgentGraphState = {
            "current_step": 0,
            "prompt": "Gói CloudCRM Pro có giá bao nhiêu?",
            "context": {"citations": []},
            "steps_history": [],
            "proposals": [],
        }

        result = node(state)
        self.assertEqual(
            result["output_text"],
            "NO_RELEVANT_KNOWLEDGE: Không tìm thấy căn cứ tri thức được kiểm chứng trong hệ thống để trả lời câu hỏi này."
        )
        self.assertEqual(result["proposals"], [])
        self.assertEqual(result["execution_state"], "COMPLETED")
        self.assertFalse(result["requires_human_approval"])
        # Ensure LLM provider was never invoked (0.0% hallucination)
        self.assertEqual(provider.invocation_count, 0)
        self.assertEqual(result["total_tokens_used"], 0)

    def test_knowledge_agent_no_citations_key_returns_no_relevant_knowledge(self):
        """When context has no citations key, fail-closed with NO_RELEVANT_KNOWLEDGE."""
        provider = MockLLMProvider()
        node = make_agent_node("KNOWLEDGE_RETRIEVAL", provider)
        state: AgentGraphState = {
            "current_step": 0,
            "prompt": "Quy trình thanh toán là gì?",
            "context": {"category": "sales"},  # no citations key
            "steps_history": [],
        }

        result = node(state)
        self.assertIn("NO_RELEVANT_KNOWLEDGE", result["output_text"])
        self.assertEqual(result["proposals"], [])
        self.assertEqual(provider.invocation_count, 0)

    def test_knowledge_agent_empty_context_dict_returns_no_relevant_knowledge(self):
        """When context is completely empty {}, fail-closed with NO_RELEVANT_KNOWLEDGE."""
        provider = MockLLMProvider()
        node = make_agent_node("KNOWLEDGE_RETRIEVAL", provider)
        state: AgentGraphState = {
            "current_step": 0,
            "prompt": "Chính sách nghỉ phép ra sao?",
            "context": {},
            "steps_history": [],
        }

        result = node(state)
        self.assertIn("NO_RELEVANT_KNOWLEDGE", result["output_text"])
        self.assertEqual(provider.invocation_count, 0)

    def test_knowledge_agent_valid_single_citation_grounds_answer(self):
        """
        When valid citations exist, the LLM is prompted strictly to ground
        its answer in safe_snippet and cite [citation_id].
        """
        expected_answer = "Theo quy định [cite_help_para_101], chính sách hoàn tiền là 30 ngày."
        provider = MockLLMProvider(default_text=expected_answer)
        node = make_agent_node("KNOWLEDGE_RETRIEVAL", provider)

        state: AgentGraphState = {
            "current_step": 0,
            "prompt": "Chính sách hoàn tiền của công ty?",
            "context": {
                "citations": [
                    {
                        "citation_id": "cite_help_para_101",
                        "source_model": "help.paragraph",
                        "source_id": "101",
                        "source_revision": "a" * 64,
                        "safe_snippet": "Chính sách hoàn tiền áp dụng trong vòng 30 ngày kể từ ngày mua.",
                        "verified_at": "2026-10-06T00:00:00Z",
                    }
                ]
            },
            "steps_history": [],
            "proposals": [],
        }

        result = node(state)
        self.assertEqual(provider.invocation_count, 1)
        self.assertEqual(result["output_text"], expected_answer)
        self.assertIn("[cite_help_para_101]", result["output_text"])
        self.assertEqual(result["citation_ids"], ["cite_help_para_101"])
        self.assertEqual(result["proposals"], [])
        self.assertEqual(result["execution_state"], "COMPLETED")

        # Verify strict instructions were injected in prompt
        last_prompt = provider.last_prompt
        self.assertIn("[cite_help_para_101]", last_prompt)
        self.assertIn("Chính sách hoàn tiền áp dụng trong vòng 30 ngày", last_prompt)
        self.assertIn("Chính sách hoàn tiền của công ty?", last_prompt)

    def test_knowledge_agent_multiple_citations_grounding(self):
        """When multiple citations are provided, all are formatted into evidence."""
        provider = MockLLMProvider(default_text="Căn cứ [cite_1] và [cite_2], sản phẩm A giá 100k, sản phẩm B giá 200k.")
        node = make_agent_node("KNOWLEDGE_RETRIEVAL", provider)

        state: AgentGraphState = {
            "current_step": 0,
            "prompt": "So sánh sản phẩm A và B",
            "context": {
                "citations": [
                    {
                        "citation_id": "cite_1",
                        "source_model": "crm.product",
                        "source_id": "1",
                        "source_revision": "1" * 64,
                        "safe_snippet": "Sản phẩm A có giá 100,000 VND.",
                        "verified_at": "2026-10-06T00:00:00Z",
                    },
                    {
                        "citation_id": "cite_2",
                        "source_model": "crm.product",
                        "source_id": "2",
                        "source_revision": "2" * 64,
                        "safe_snippet": "Sản phẩm B có giá 200,000 VND.",
                        "verified_at": "2026-10-06T00:00:00Z",
                    },
                ]
            },
            "steps_history": [],
        }

        result = node(state)
        self.assertEqual(provider.invocation_count, 1)
        self.assertEqual(result["citation_ids"], ["cite_1", "cite_2"])
        last_step = result["steps_history"][-1]
        self.assertEqual(last_step["citation_ids"], ["cite_1", "cite_2"])
        self.assertIn("[cite_1]", provider.last_prompt)
        self.assertIn("[cite_2]", provider.last_prompt)

    def test_knowledge_agent_pydantic_citation_dto_objects(self):
        """Verify that passing CitationDTO instances directly in context works seamlessly."""
        provider = MockLLMProvider(default_text="Thông tin hỗ trợ [cite_pydantic].")
        node = make_agent_node("KNOWLEDGE_RETRIEVAL", provider)

        dto = CitationDTO(
            citation_id="cite_pydantic",
            source_model="help.paragraph",
            source_id="202",
            source_revision="d" * 64,
            safe_snippet="Hướng dẫn sử dụng API",
            verified_at="2026-10-06T00:00:00Z",
        )

        state: AgentGraphState = {
            "current_step": 0,
            "prompt": "Hướng dẫn API?",
            "context": {"citations": [dto]},
            "steps_history": [],
        }

        result = node(state)
        self.assertEqual(result["citation_ids"], ["cite_pydantic"])
        self.assertIn("[cite_pydantic]", provider.last_prompt)
        self.assertIn("Hướng dẫn sử dụng API", provider.last_prompt)

    def test_knowledge_agent_out_of_scope_query(self):
        """Test Knowledge Agent handling an out-of-scope question with limited citations."""
        provider = MockLLMProvider(default_text="Bằng chứng hiện tại [cite_crm_only] không đề cập đến thông tin thời tiết.")
        node = make_agent_node("KNOWLEDGE_RETRIEVAL", provider)

        state: AgentGraphState = {
            "current_step": 0,
            "prompt": "Thời tiết ngày mai ở Hà Nội thế nào?",
            "context": {
                "citations": [
                    {
                        "citation_id": "cite_crm_only",
                        "source_model": "crm.product",
                        "source_id": "1",
                        "source_revision": "e" * 64,
                        "safe_snippet": "Phần mềm CRM quản trị doanh nghiệp.",
                        "verified_at": "2026-10-06T00:00:00Z",
                    }
                ]
            },
            "steps_history": [],
        }

        result = node(state)
        self.assertEqual(result["execution_state"], "COMPLETED")
        self.assertEqual(result["citation_ids"], ["cite_crm_only"])
        self.assertEqual(result["proposals"], [])

    def test_sidecar_full_stategraph_execution_with_citations(self):
        """Test end-to-end execution of KNOWLEDGE_RETRIEVAL through the compiled StateGraph."""
        provider = MockLLMProvider(default_text="Theo quy định [cite_graph_1], thời gian làm việc là 8h.")
        graph = build_reasoning_graph(provider=provider)
        run_id = str(uuid.uuid4())

        state: AgentGraphState = {
            "run_id": run_id,
            "agent_type": "KNOWLEDGE_RETRIEVAL",
            "prompt": "Thời gian làm việc?",
            "context": {
                "citations": [
                    {
                        "citation_id": "cite_graph_1",
                        "source_model": "help.paragraph",
                        "source_id": "12",
                        "source_revision": "f" * 64,
                        "safe_snippet": "Thời gian làm việc từ thứ Hai đến thứ Sáu, 8:00 - 17:00.",
                        "verified_at": "2026-10-06T00:00:00Z",
                    }
                ]
            },
            "budget_max_steps": 10,
            "budget_tool_limit": 5,
            "budget_token_ceiling": 15000,
            "current_step": 0,
            "tools_invoked_count": 0,
            "total_tokens_used": 0,
            "proposals": [],
            "steps_history": [],
        }

        config = {"configurable": {"thread_id": run_id}}
        result = graph.invoke(state, config=config)

        self.assertEqual(result["execution_state"], "COMPLETED")
        self.assertIn("[cite_graph_1]", result["output_text"])
        self.assertEqual(result["proposals"], [])
        node_names = [s["node_name"] for s in result["steps_history"]]
        self.assertIn("route", node_names)
        self.assertIn("knowledge_retrieval_agent", node_names)
        self.assertIn("submit_proposal", node_names)
        self.assertIn("render_response", node_names)


class WP4TransactionalOutboxSignalsTestCase(TestCase):
    """
    Integration tests for Transactional Outbox Signals emitted on
    help.Paragraph and crm.Product domain mutations.
    """

    def setUp(self):
        self.currency = Currency.objects.create(name="VND_WP4")
        self.page = Page.objects.create(
            title="WP4 Test Help Page",
            app_label="help",
            model="paragraph"
        )
        self.group_sales = Group.objects.create(name="WP4_Sales_Group")
        self.group_support = Group.objects.create(name="WP4_Support_Group")

    def test_paragraph_create_emits_outbox_event(self):
        """
        Creating a Paragraph (e.g. draft=False, verification_required=False)
        must atomically emit an OutboxEvent with change_type='CREATE'.
        """
        initial_count = OutboxEvent.objects.filter(event_type="knowledge.source_invalidated").count()

        para = Paragraph.objects.create(
            document=self.page,
            title="Chính sách bảo mật",
            content="Mọi dữ liệu khách hàng được mã hóa chuẩn AES-256.",
            draft=False,
            verification_required=False,
            language_code="vi",
        )

        events = OutboxEvent.objects.filter(
            event_type="knowledge.source_invalidated",
            business_key=f"help.paragraph:{para.id}"
        )
        self.assertEqual(events.count(), 1)
        event = events.first()
        self.assertEqual(event.status, OutboxStatus.PENDING)
        self.assertEqual(event.payload["source_model"], "help.paragraph")
        self.assertEqual(event.payload["source_id"], str(para.id))
        self.assertEqual(event.payload["change_type"], "CREATE")
        self.assertTrue("timestamp" in event.payload)

    def test_paragraph_update_content_emits_outbox_event(self):
        """Updating Paragraph content emits an OutboxEvent with change_type='UPDATE'."""
        para = Paragraph.objects.create(
            document=self.page,
            title="Hướng dẫn",
            content="Nội dung ban đầu.",
            draft=False,
            verification_required=False,
        )

        para.content = "Nội dung cập nhật mới."
        para.save()

        events = OutboxEvent.objects.filter(
            event_type="knowledge.source_invalidated",
            business_key=f"help.paragraph:{para.id}"
        ).order_by("created_at")

        self.assertEqual(events.count(), 2)
        create_event = events[0]
        update_event = events[1]

        self.assertEqual(create_event.payload["change_type"], "CREATE")
        self.assertEqual(update_event.payload["change_type"], "UPDATE")
        self.assertEqual(update_event.payload["source_id"], str(para.id))

    def test_paragraph_delete_emits_outbox_event(self):
        """Deleting a Paragraph emits an OutboxEvent with change_type='DELETE'."""
        para = Paragraph.objects.create(
            document=self.page,
            title="Đoạn văn tạm thời",
            content="Sẽ bị xóa sớm.",
        )
        para_id = str(para.id)

        para.delete()

        delete_events = OutboxEvent.objects.filter(
            event_type="knowledge.source_invalidated",
            business_key=f"help.paragraph:{para_id}",
            payload__change_type="DELETE"
        )
        self.assertEqual(delete_events.count(), 1)
        event = delete_events.first()
        self.assertEqual(event.payload["source_model"], "help.paragraph")
        self.assertEqual(event.payload["source_id"], para_id)
        self.assertEqual(event.payload["change_type"], "DELETE")

    def test_paragraph_groups_add_emits_outbox_event(self):
        """Adding a group to Paragraph via m2m_changed emits an OutboxEvent with change_type='UPDATE'."""
        para = Paragraph.objects.create(
            document=self.page,
            title="Tài liệu nội bộ",
            content="Chỉ dành cho phòng kinh doanh.",
        )

        para.groups.add(self.group_sales)

        m2m_events = OutboxEvent.objects.filter(
            event_type="knowledge.source_invalidated",
            business_key=f"help.paragraph:{para.id}",
            payload__change_type="UPDATE"
        )
        self.assertTrue(m2m_events.exists())

    def test_paragraph_groups_remove_emits_revoke_acl_event(self):
        """
        Removing a group from Paragraph via m2m_changed emits an OutboxEvent
        with change_type='REVOKE_ACL' to invalidate cached knowledge views.
        """
        para = Paragraph.objects.create(
            document=self.page,
            title="Tài liệu giới hạn",
            content="Tài liệu chỉ cho nhóm hỗ trợ.",
        )
        para.groups.add(self.group_support)

        # Now remove group
        para.groups.remove(self.group_support)

        revoke_events = OutboxEvent.objects.filter(
            event_type="knowledge.source_invalidated",
            business_key=f"help.paragraph:{para.id}",
            payload__change_type="REVOKE_ACL"
        )
        self.assertEqual(revoke_events.count(), 1)
        event = revoke_events.first()
        self.assertEqual(event.payload["source_model"], "help.paragraph")
        self.assertEqual(event.payload["source_id"], str(para.id))
        self.assertEqual(event.payload["change_type"], "REVOKE_ACL")

    def test_paragraph_groups_clear_emits_revoke_acl_event(self):
        """Clearing groups from Paragraph emits change_type='REVOKE_ACL'."""
        para = Paragraph.objects.create(
            document=self.page,
            title="Tài liệu nhiều nhóm",
            content="Tài liệu chia sẻ rộng rãi.",
        )
        para.groups.add(self.group_sales, self.group_support)

        # Clear groups
        para.groups.clear()

        revoke_events = OutboxEvent.objects.filter(
            event_type="knowledge.source_invalidated",
            business_key=f"help.paragraph:{para.id}",
            payload__change_type="REVOKE_ACL"
        )
        self.assertTrue(revoke_events.exists())

    def test_product_create_emits_outbox_event(self):
        """Creating a crm.Product emits an OutboxEvent with change_type='CREATE'."""
        prod = Product.objects.create(
            name="CloudCRM Enterprise WP4",
            description="Phiên bản doanh nghiệp đầy đủ tính năng.",
            price=Decimal("5000000.00"),
            currency=self.currency,
            on_sale=True,
        )

        events = OutboxEvent.objects.filter(
            event_type="knowledge.source_invalidated",
            business_key=f"crm.product:{prod.id}"
        )
        self.assertEqual(events.count(), 1)
        event = events.first()
        self.assertEqual(event.payload["source_model"], "crm.product")
        self.assertEqual(event.payload["source_id"], str(prod.id))
        self.assertEqual(event.payload["change_type"], "CREATE")
        self.assertEqual(event.status, OutboxStatus.PENDING)

    def test_product_update_price_emits_outbox_event(self):
        """Updating Product price emits an OutboxEvent with change_type='UPDATE'."""
        prod = Product.objects.create(
            name="CloudCRM Basic WP4",
            price=Decimal("100000.00"),
            currency=self.currency,
        )

        prod.price = Decimal("150000.00")
        prod.save()

        events = OutboxEvent.objects.filter(
            event_type="knowledge.source_invalidated",
            business_key=f"crm.product:{prod.id}"
        ).order_by("created_at")

        self.assertEqual(events.count(), 2)
        self.assertEqual(events[0].payload["change_type"], "CREATE")
        self.assertEqual(events[1].payload["change_type"], "UPDATE")

    def test_product_delete_emits_outbox_event(self):
        """Deleting a Product emits an OutboxEvent with change_type='DELETE'."""
        prod = Product.objects.create(
            name="Product To Delete",
            price=Decimal("50000.00"),
            currency=self.currency,
        )
        prod_id = str(prod.id)
        prod.delete()

        delete_events = OutboxEvent.objects.filter(
            event_type="knowledge.source_invalidated",
            business_key=f"crm.product:{prod_id}",
            payload__change_type="DELETE"
        )
        self.assertEqual(delete_events.count(), 1)
        self.assertEqual(delete_events.first().payload["source_model"], "crm.product")

    def test_transactional_atomicity_rollback_discards_outbox_event(self):
        """
        Transactional Atomicity Verification:
        If an outer transaction is rolled back, the generated OutboxEvent
        MUST NOT be committed to the database.
        """
        target_title = f"Rollback Paragraph {uuid.uuid4()}"
        outbox_count_before = OutboxEvent.objects.count()

        try:
            with transaction.atomic():
                para = Paragraph.objects.create(
                    document=self.page,
                    title=target_title,
                    content="Nội dung sẽ bị rollback hoàn toàn.",
                )
                # Verify that within transaction, OutboxEvent exists in memory/session
                para_id = str(para.id)
                self.assertTrue(
                    OutboxEvent.objects.filter(business_key=f"help.paragraph:{para_id}").exists()
                )
                # Simulate unhandled domain error causing rollback
                raise RuntimeError("Intentional rollback triggered to test atomicity.")
        except RuntimeError:
            pass

        # After rollback: neither Paragraph nor OutboxEvent must exist in DB
        self.assertFalse(Paragraph.objects.filter(title=target_title).exists())
        self.assertEqual(OutboxEvent.objects.count(), outbox_count_before)

    def test_outbox_event_payload_schema_and_hash_integrity(self):
        """Verify OutboxEvent payload keys and cryptographic SHA-256 payload_hash integrity."""
        prod = Product.objects.create(
            name="CloudCRM Integrity Test",
            currency=self.currency,
        )

        event = OutboxEvent.objects.get(
            event_type="knowledge.source_invalidated",
            business_key=f"crm.product:{prod.id}"
        )

        expected_hash = canonical_json_hash(event.payload)
        self.assertEqual(event.payload_hash, expected_hash)
        self.assertEqual(event.schema_version, "1.0.0")
        self.assertEqual(event.producer, "django_control_plane")
        self.assertEqual(event.redaction_class, "STRICT_PII")

        # Required payload fields check
        payload = event.payload
        self.assertIn("source_model", payload)
        self.assertIn("source_id", payload)
        self.assertIn("change_type", payload)
        self.assertIn("timestamp", payload)

    def test_reverse_m2m_changed_group_paragraphs(self):
        """Verify m2m_changed reverse direction: modifying paragraphs from Group instance."""
        para1 = Paragraph.objects.create(document=self.page, title="Reverse Para 1")
        para2 = Paragraph.objects.create(document=self.page, title="Reverse Para 2")

        # Add from Group side
        self.group_sales.paragraph_set.add(para1, para2)

        # Remove from Group side -> should emit REVOKE_ACL for both paragraphs
        self.group_sales.paragraph_set.remove(para1)

        revoke_events = OutboxEvent.objects.filter(
            event_type="knowledge.source_invalidated",
            business_key=f"help.paragraph:{para1.id}",
            payload__change_type="REVOKE_ACL"
        )
        self.assertTrue(revoke_events.exists())

    def test_signal_not_fired_on_raw_fixture_load(self):
        """Signals must not emit OutboxEvents when raw=True (e.g. loaddata)."""
        count_before = OutboxEvent.objects.count()
        para = Paragraph(
            document=self.page,
            title="Raw Fixture Para",
            content="Loaded via fixture",
        )
        # Call signal handler manually with raw=True
        from agent_runtime.signals.knowledge_invalidation import handle_source_model_post_save
        handle_source_model_post_save(
            sender=Paragraph,
            instance=para,
            created=True,
            raw=True,
        )
        count_after = OutboxEvent.objects.count()
        self.assertEqual(count_before, count_after)
