"""
Unit & Contract Tests for Phase 09 WP1 - Sales Guidance DTOs Layer.
Tests cover:
- DTO validation, field constraints, enums, optional fields
- Pydantic extra='forbid' validation error on unexpected fields
- Immutability (frozen=True) checks
- INVAR-P09-01 enforcement: draft_status always 'DRAFT', is_draft=True, human_verification_required=True
- INVAR-P09-02 enforcement: GROUNDED_ANSWER requires verified citations and non-empty answer
- INVAR-P09-03 enforcement: NO_RELEVANT_KNOWLEDGE requires confidence == 0.0 (Zero Fabricated Confidence)
- PII scrubbing & clean string validation
- JSON Serialization & Deserialization roundtrip
- Package re-export verification
"""

from datetime import datetime, timezone as dt_timezone
import unittest

from pydantic import ValidationError

from agent_runtime.dto.sales_guidance_dtos import (
    ProductFitStatus,
    UncertaintyLevel,
    GuidanceStatus,
    CitationDTO,
    SalesGuidanceRequestDTO,
    ProductFitItemDTO,
    ProductFitDraftDTO,
    SalesGuidanceResponseDTO,
    scrub_pii,
    validate_clean_string,
)
import agent_runtime.dto as dto_pkg


class TestPhase09Enums(unittest.TestCase):
    """Tests for Phase 09 Enums."""

    def test_product_fit_status_enum_values(self):
        self.assertEqual(ProductFitStatus.COMPATIBLE, "COMPATIBLE")
        self.assertEqual(ProductFitStatus.PARTIAL_FIT, "PARTIAL_FIT")
        self.assertEqual(ProductFitStatus.INCOMPATIBLE, "INCOMPATIBLE")
        self.assertEqual(ProductFitStatus.UNKNOWN, "UNKNOWN")
        self.assertIsInstance(ProductFitStatus.COMPATIBLE, str)

    def test_uncertainty_level_enum_values(self):
        self.assertEqual(UncertaintyLevel.LOW, "LOW")
        self.assertEqual(UncertaintyLevel.MEDIUM, "MEDIUM")
        self.assertEqual(UncertaintyLevel.HIGH, "HIGH")
        self.assertEqual(UncertaintyLevel.UNKNOWN, "UNKNOWN")
        self.assertIsInstance(UncertaintyLevel.LOW, str)

    def test_guidance_status_enum_values(self):
        self.assertEqual(GuidanceStatus.GROUNDED_ANSWER, "GROUNDED_ANSWER")
        self.assertEqual(GuidanceStatus.NO_RELEVANT_KNOWLEDGE, "NO_RELEVANT_KNOWLEDGE")
        self.assertEqual(GuidanceStatus.HANDOFF_REQUIRED, "HANDOFF_REQUIRED")
        self.assertEqual(GuidanceStatus.ERROR, "ERROR")
        self.assertIsInstance(GuidanceStatus.GROUNDED_ANSWER, str)


class TestPIIScrubbingAndCleanString(unittest.TestCase):
    """Tests for PII sanitization and string cleaning utilities."""

    def test_scrub_pii_emails_and_phones(self):
        raw = "Contact customer at john.doe@example.com or phone 0912345678 regarding deal."
        scrubbed = scrub_pii(raw)
        self.assertNotIn("john.doe@example.com", scrubbed)
        self.assertNotIn("0912345678", scrubbed)
        self.assertIn("[REDACTED_EMAIL]", scrubbed)
        self.assertIn("[REDACTED_PHONE]", scrubbed)

    def test_scrub_pii_credential_tokens(self):
        raw = "Authorization: Bearer secret_token_12345 with password=MySecretPass123"
        scrubbed = scrub_pii(raw)
        self.assertNotIn("secret_token_12345", scrubbed)
        self.assertNotIn("MySecretPass123", scrubbed)
        self.assertIn("[REDACTED_TOKEN]", scrubbed)
        self.assertIn("[REDACTED_CREDENTIAL]", scrubbed)

    def test_validate_clean_string_valid(self):
        clean = validate_clean_string("   Valid Company Name   ", field_name="name")
        self.assertEqual(clean, "Valid Company Name")

    def test_validate_clean_string_empty_or_whitespace(self):
        with self.assertRaises(ValueError) as ctx:
            validate_clean_string("   ", field_name="test_field")
        self.assertIn("must not be empty or whitespace only", str(ctx.exception))

    def test_validate_clean_string_rejects_raw_secrets(self):
        with self.assertRaises(ValueError) as ctx:
            validate_clean_string("Using bearer token123 to authenticate", field_name="auth_header")
        self.assertIn("forbidden sensitive credential substring", str(ctx.exception))


class TestCitationDTO(unittest.TestCase):
    """Tests for CitationDTO contract and invariants."""

    def _sample_valid_citation(self) -> CitationDTO:
        return CitationDTO(
            citation_id="cite_help_paragraph_12_0",
            source_model="help.paragraph",
            source_id="12",
            source_revision="a" * 64,
            graph_path=["PRODUCT:crm-standard", "GOVERNED_BY", "POLICY:sla-gold"],
            safe_snippet="Gói dịch vụ cam kết SLA 99.9% uptime 24/7.",
            verified_at=datetime.now(dt_timezone.utc),
            confidence_score=0.95,
        )

    def test_citation_dto_valid(self):
        cite = self._sample_valid_citation()
        self.assertEqual(cite.citation_id, "cite_help_paragraph_12_0")
        self.assertEqual(cite.source_model, "help.paragraph")
        self.assertEqual(len(cite.source_revision), 64)
        self.assertEqual(cite.confidence_score, 0.95)

    def test_citation_dto_source_model_whitelist(self):
        # Product model is valid
        cite_prod = CitationDTO(
            citation_id="cite_crm_product_5_0",
            source_model="crm.product",
            source_id="5",
            source_revision="b" * 64,
            safe_snippet="Product A: Price 1000 USD",
        )
        self.assertEqual(cite_prod.source_model, "crm.product")

        # Non-whitelisted model must raise ValidationError
        with self.assertRaises(ValidationError):
            CitationDTO(
                citation_id="cite_crm_deal_1_0",
                source_model="crm.deal",
                source_id="1",
                source_revision="b" * 64,
                safe_snippet="Deal info",
            )

    def test_citation_dto_revision_hash_length(self):
        with self.assertRaises(ValidationError):
            CitationDTO(
                citation_id="cite_1",
                source_model="help.paragraph",
                source_id="1",
                source_revision="short_hash",  # Must be exactly 64
                safe_snippet="Snippet",
            )

    def test_citation_dto_forbid_raw_secrets(self):
        with self.assertRaises(ValidationError):
            CitationDTO(
                citation_id="cite_1",
                source_model="help.paragraph",
                source_id="1",
                source_revision="c" * 64,
                safe_snippet="Contains password=SuperAdminPass here",
            )

    def test_citation_dto_extra_fields_forbidden(self):
        with self.assertRaises(ValidationError):
            CitationDTO(
                citation_id="cite_1",
                source_model="help.paragraph",
                source_id="1",
                source_revision="c" * 64,
                safe_snippet="Snippet",
                unknown_field="extra_value",
            )

    def test_citation_dto_immutable(self):
        cite = self._sample_valid_citation()
        with self.assertRaises(ValidationError):
            cite.confidence_score = 0.5


class TestSalesGuidanceRequestDTO(unittest.TestCase):
    """Tests for SalesGuidanceRequestDTO contract and validation."""

    def test_request_dto_valid_global_scope(self):
        req = SalesGuidanceRequestDTO(query="Chính sách bảo hành cho gói Enterprise?")
        self.assertEqual(req.query, "Chính sách bảo hành cho gói Enterprise?")
        self.assertEqual(req.scope, "global")
        self.assertEqual(req.top_k, 5)
        self.assertEqual(req.min_similarity, 0.5)
        self.assertTrue(req.include_product_fit)
        self.assertIsNone(req.deal_id)
        self.assertIsNone(req.request_id)

    def test_request_dto_query_empty_or_whitespace(self):
        with self.assertRaises(ValidationError):
            SalesGuidanceRequestDTO(query="")
        with self.assertRaises(ValidationError):
            SalesGuidanceRequestDTO(query="   \n  \t  ")

    def test_request_dto_query_max_length(self):
        too_long = "x" * 2001
        with self.assertRaises(ValidationError):
            SalesGuidanceRequestDTO(query=too_long)

    def test_request_dto_bounds_top_k(self):
        with self.assertRaises(ValidationError):
            SalesGuidanceRequestDTO(query="Valid query", top_k=0)
        with self.assertRaises(ValidationError):
            SalesGuidanceRequestDTO(query="Valid query", top_k=51)

    def test_request_dto_bounds_min_similarity(self):
        with self.assertRaises(ValidationError):
            SalesGuidanceRequestDTO(query="Valid query", min_similarity=-0.1)
        with self.assertRaises(ValidationError):
            SalesGuidanceRequestDTO(query="Valid query", min_similarity=1.1)

    def test_request_dto_extra_fields_forbidden(self):
        with self.assertRaises(ValidationError):
            SalesGuidanceRequestDTO(
                query="Valid query",
                injected_flag=True,
            )

    def test_request_dto_immutable(self):
        req = SalesGuidanceRequestDTO(query="Valid query")
        with self.assertRaises(ValidationError):
            req.scope = "deal"

    def test_request_dto_record_context_validation_success(self):
        # Scope deal with deal_id
        req_deal = SalesGuidanceRequestDTO(
            query="Tư vấn gói giải pháp cho Deal này",
            scope="deal",
            deal_id=101,
        )
        self.assertEqual(req_deal.deal_id, 101)

        # Scope request with request_id
        req_req = SalesGuidanceRequestDTO(
            query="Tư vấn xử lý Request này",
            scope="request",
            request_id=202,
        )
        self.assertEqual(req_req.request_id, 202)

        # Scope record with deal_id
        req_rec = SalesGuidanceRequestDTO(
            query="Tư vấn bản ghi",
            scope="record",
            deal_id=303,
        )
        self.assertEqual(req_rec.deal_id, 303)

    def test_request_dto_record_context_validation_failures(self):
        # Scope deal without deal_id
        with self.assertRaises(ValidationError) as ctx:
            SalesGuidanceRequestDTO(
                query="Tư vấn cho deal",
                scope="deal",
                deal_id=None,
            )
        self.assertIn("Scope 'deal' requires deal_id", str(ctx.exception))

        # Scope request without request_id
        with self.assertRaises(ValidationError) as ctx:
            SalesGuidanceRequestDTO(
                query="Tư vấn cho request",
                scope="request",
                request_id=None,
            )
        self.assertIn("Scope 'request' requires request_id", str(ctx.exception))

        # Scope record without any id
        with self.assertRaises(ValidationError) as ctx:
            SalesGuidanceRequestDTO(
                query="Tư vấn cho record",
                scope="record",
            )
        self.assertIn("requires either deal_id or request_id", str(ctx.exception))


class TestProductFitItemDTO(unittest.TestCase):
    """Tests for ProductFitItemDTO."""

    def test_product_fit_item_dto_valid(self):
        item = ProductFitItemDTO(
            product_id=42,
            product_name="Cloud CRM Pro",
            fit_status=ProductFitStatus.COMPATIBLE,
            compatibility_score=0.92,
            fit_reasons=["Đáp ứng yêu cầu 100 người dùng", "Hỗ trợ API REST"],
            governing_policies=["POL_SLA_TIER1", "POL_DISCOUNT_CORP"],
            citation_ids=["cite_help_paragraph_12_0"],
            key_assumptions=["Khách hàng có đội ngũ IT quản trị"],
            uncertainty_tier=UncertaintyLevel.LOW,
        )
        self.assertEqual(item.product_id, 42)
        self.assertEqual(item.product_name, "Cloud CRM Pro")
        self.assertEqual(item.fit_status, ProductFitStatus.COMPATIBLE)
        self.assertEqual(item.compatibility_score, 0.92)
        self.assertEqual(len(item.fit_reasons), 2)

    def test_product_fit_item_dto_score_bounds(self):
        with self.assertRaises(ValidationError):
            ProductFitItemDTO(
                product_id=1,
                product_name="Product A",
                fit_status=ProductFitStatus.COMPATIBLE,
                compatibility_score=1.5,
            )
        with self.assertRaises(ValidationError):
            ProductFitItemDTO(
                product_id=1,
                product_name="Product A",
                fit_status=ProductFitStatus.COMPATIBLE,
                compatibility_score=-0.1,
            )

    def test_product_fit_item_dto_extra_fields_forbidden(self):
        with self.assertRaises(ValidationError):
            ProductFitItemDTO(
                product_id=1,
                product_name="Product A",
                fit_status=ProductFitStatus.COMPATIBLE,
                disallowed_attr="value",
            )

    def test_product_fit_item_dto_empty_name(self):
        with self.assertRaises(ValidationError):
            ProductFitItemDTO(
                product_id=1,
                product_name="   ",
                fit_status=ProductFitStatus.COMPATIBLE,
            )


class TestProductFitDraftDTO(unittest.TestCase):
    """Tests for ProductFitDraftDTO and INVAR-P09-01 enforcement."""

    def _sample_valid_draft(self) -> ProductFitDraftDTO:
        item = ProductFitItemDTO(
            product_id=1,
            product_name="Standard Solution",
            fit_status=ProductFitStatus.PARTIAL_FIT,
            compatibility_score=0.75,
        )
        return ProductFitDraftDTO(
            deal_id=10,
            overall_status=ProductFitStatus.PARTIAL_FIT,
            recommended_products=[item],
            key_assumptions=["Khách hàng chưa thanh toán phí khởi tạo"],
            confidence_level=UncertaintyLevel.MEDIUM,
            total_evidence_count=1,
        )

    def test_valid_product_fit_draft_dto_defaults(self):
        draft = self._sample_valid_draft()
        self.assertTrue(draft.is_draft)
        self.assertEqual(draft.draft_status, "DRAFT")
        self.assertTrue(draft.human_verification_required)
        self.assertIn("Bản nháp gợi ý từ AI", draft.notice)

    def test_invar_p09_01_forbid_is_draft_false(self):
        with self.assertRaises(ValidationError) as ctx:
            ProductFitDraftDTO(
                deal_id=10,
                is_draft=False,  # Forbidden!
                overall_status=ProductFitStatus.COMPATIBLE,
                confidence_level=UncertaintyLevel.LOW,
            )
        self.assertIn("INVAR-P09-01", str(ctx.exception))
        self.assertIn("is_draft must always be True", str(ctx.exception))

    def test_invar_p09_01_forbid_applied_status(self):
        for illegal_status in ["APPLIED", "COMMITTED", "APPROVED", "SYNCED"]:
            with self.subTest(status=illegal_status):
                with self.assertRaises(ValidationError) as ctx:
                    ProductFitDraftDTO(
                        deal_id=10,
                        draft_status=illegal_status,  # Forbidden!
                        overall_status=ProductFitStatus.COMPATIBLE,
                        confidence_level=UncertaintyLevel.LOW,
                    )
                self.assertIn("INVAR-P09-01", str(ctx.exception))
                self.assertIn("draft_status must always be 'DRAFT'", str(ctx.exception))

    def test_invar_p09_01_forbid_human_verification_false(self):
        with self.assertRaises(ValidationError) as ctx:
            ProductFitDraftDTO(
                deal_id=10,
                human_verification_required=False,  # Forbidden!
                overall_status=ProductFitStatus.COMPATIBLE,
                confidence_level=UncertaintyLevel.LOW,
            )
        self.assertIn("INVAR-P09-01", str(ctx.exception))
        self.assertIn("human_verification_required must always be True", str(ctx.exception))

    def test_product_fit_draft_dto_extra_fields_forbidden(self):
        with self.assertRaises(ValidationError):
            ProductFitDraftDTO(
                deal_id=10,
                overall_status=ProductFitStatus.COMPATIBLE,
                confidence_level=UncertaintyLevel.LOW,
                auto_apply=True,
            )


class TestSalesGuidanceResponseDTO(unittest.TestCase):
    """Tests for SalesGuidanceResponseDTO, INVAR-P09-02, and INVAR-P09-03."""

    def _sample_citation(self) -> CitationDTO:
        return CitationDTO(
            citation_id="cite_help_para_1_0",
            source_model="help.paragraph",
            source_id="1",
            source_revision="d" * 64,
            safe_snippet="Chính sách bảo hành 12 tháng theo tiêu chuẩn.",
            confidence_score=0.98,
        )

    def test_invar_p09_03_no_relevant_knowledge_confidence_zero_success(self):
        resp = SalesGuidanceResponseDTO(
            status=GuidanceStatus.NO_RELEVANT_KNOWLEDGE,
            confidence=0.0,
            reason_code="NO_VERIFIED_EVIDENCE",
            answer_text=None,
            citations=[],
        )
        self.assertEqual(resp.status, GuidanceStatus.NO_RELEVANT_KNOWLEDGE)
        self.assertEqual(resp.confidence, 0.0)
        self.assertEqual(resp.reason_code, "NO_VERIFIED_EVIDENCE")

    def test_invar_p09_03_no_relevant_knowledge_fabricated_confidence_rejected(self):
        with self.assertRaises(ValidationError) as ctx:
            SalesGuidanceResponseDTO(
                status=GuidanceStatus.NO_RELEVANT_KNOWLEDGE,
                confidence=0.85,  # Violates INVAR-P09-03!
                reason_code="NO_VERIFIED_EVIDENCE",
            )
        self.assertIn("INVAR-P09-03", str(ctx.exception))
        self.assertIn("confidence must be 0.0 when status is NO_RELEVANT_KNOWLEDGE", str(ctx.exception))

    def test_invar_p09_02_grounded_answer_requires_citations(self):
        with self.assertRaises(ValidationError) as ctx:
            SalesGuidanceResponseDTO(
                status=GuidanceStatus.GROUNDED_ANSWER,
                answer_text="Đây là câu trả lời không có trích dẫn.",
                citations=[],  # Empty citations violates INVAR-P09-02!
                confidence=0.9,
            )
        self.assertIn("INVAR-P09-02", str(ctx.exception))
        self.assertIn("GROUNDED_ANSWER requires at least one verified citation", str(ctx.exception))

    def test_grounded_answer_requires_answer_text(self):
        cite = self._sample_citation()
        with self.assertRaises(ValidationError) as ctx:
            SalesGuidanceResponseDTO(
                status=GuidanceStatus.GROUNDED_ANSWER,
                answer_text=None,  # Empty answer text
                citations=[cite],
                confidence=0.9,
            )
        self.assertIn("GROUNDED_ANSWER requires non-empty answer_text", str(ctx.exception))

    def test_grounded_answer_full_success(self):
        cite = self._sample_citation()
        resp = SalesGuidanceResponseDTO(
            status=GuidanceStatus.GROUNDED_ANSWER,
            answer_text="Thời hạn bảo hành tiêu chuẩn là 12 tháng [cite_help_para_1_0].",
            citations=[cite],
            confidence=0.98,
            uncertainty=UncertaintyLevel.LOW,
            active_index_run_id="run_20261006_01",
            active_version=1,
            context_hash="e" * 64,
            model_release="sales-guidance-v1",
        )
        self.assertEqual(resp.status, GuidanceStatus.GROUNDED_ANSWER)
        self.assertEqual(len(resp.citations), 1)
        self.assertEqual(resp.confidence, 0.98)

    def test_handoff_required_validation(self):
        # Missing both reason_code and handoff_reason -> raises ValidationError
        with self.assertRaises(ValidationError) as ctx:
            SalesGuidanceResponseDTO(
                status=GuidanceStatus.HANDOFF_REQUIRED,
                confidence=0.5,
            )
        self.assertIn("HANDOFF_REQUIRED status requires either handoff_reason or reason_code", str(ctx.exception))

        # Valid with handoff_reason
        resp = SalesGuidanceResponseDTO(
            status=GuidanceStatus.HANDOFF_REQUIRED,
            confidence=0.5,
            handoff_reason="Mâu thuẫn giữa 2 chính sách chiết khấu chưa có quan hệ SUPERSEDES.",
            reason_code="POLICY_CONFLICT",
        )
        self.assertEqual(resp.status, GuidanceStatus.HANDOFF_REQUIRED)
        self.assertEqual(resp.reason_code, "POLICY_CONFLICT")

    def test_error_status_validation(self):
        # Missing error_message and reason_code -> raises ValidationError
        with self.assertRaises(ValidationError) as ctx:
            SalesGuidanceResponseDTO(
                status=GuidanceStatus.ERROR,
            )
        self.assertIn("ERROR status requires either error_message or reason_code", str(ctx.exception))

        # Valid with error_message
        resp = SalesGuidanceResponseDTO(
            status=GuidanceStatus.ERROR,
            error_message="Downstream Sidecar service timed out after 30s.",
            reason_code="SIDECAR_TIMEOUT",
        )
        self.assertEqual(resp.status, GuidanceStatus.ERROR)
        self.assertEqual(resp.reason_code, "SIDECAR_TIMEOUT")

    def test_response_dto_extra_fields_forbidden(self):
        with self.assertRaises(ValidationError):
            SalesGuidanceResponseDTO(
                status=GuidanceStatus.NO_RELEVANT_KNOWLEDGE,
                confidence=0.0,
                reason_code="NO_EVIDENCE",
                unrecognized_payload={"attack": 1},
            )


class TestJSONSerializationAndRoundtrip(unittest.TestCase):
    """Tests for Pydantic V2 JSON serialization and deserialization."""

    def test_full_response_dto_json_roundtrip(self):
        cite = CitationDTO(
            citation_id="cite_help_para_10_0",
            source_model="help.paragraph",
            source_id="10",
            source_revision="f" * 64,
            graph_path=["PRODUCT:cloud-crm", "POLICY:sla-tier1"],
            safe_snippet="SLA cam kết 99.9% cho gói Enterprise.",
            confidence_score=0.96,
        )
        item = ProductFitItemDTO(
            product_id=10,
            product_name="Cloud CRM Enterprise",
            fit_status=ProductFitStatus.COMPATIBLE,
            compatibility_score=0.96,
            fit_reasons=["Đáp ứng toàn bộ SLA yêu cầu"],
            governing_policies=["POL_SLA_TIER1"],
            citation_ids=["cite_help_para_10_0"],
            key_assumptions=["Triển khai trên Private Cloud"],
            uncertainty_tier=UncertaintyLevel.LOW,
        )
        draft = ProductFitDraftDTO(
            deal_id=99,
            overall_status=ProductFitStatus.COMPATIBLE,
            recommended_products=[item],
            key_assumptions=["Cần tối thiểu 50 license"],
            confidence_level=UncertaintyLevel.LOW,
            total_evidence_count=1,
        )
        original = SalesGuidanceResponseDTO(
            status=GuidanceStatus.GROUNDED_ANSWER,
            answer_text="Gói Cloud CRM Enterprise là giải pháp phù hợp nhất [cite_help_para_10_0].",
            citations=[cite],
            confidence=0.96,
            uncertainty=UncertaintyLevel.LOW,
            product_fit_draft=draft,
            key_assumptions=["Khách hàng có ngân sách > 5000 USD"],
            human_verification_required=True,
            active_index_run_id="run_test_01",
            active_version=2,
            context_hash="0" * 64,
            model_release="sales-guidance-v1",
            cached=False,
        )

        # 1. Serialize to JSON
        json_data = original.model_dump_json()
        self.assertIsInstance(json_data, str)
        self.assertIn("cite_help_para_10_0", json_data)
        self.assertIn("Cloud CRM Enterprise", json_data)
        self.assertIn("GROUNDED_ANSWER", json_data)
        self.assertIn("DRAFT", json_data)

        # 2. Deserialize from JSON
        restored = SalesGuidanceResponseDTO.model_validate_json(json_data)
        self.assertEqual(restored.status, original.status)
        self.assertEqual(restored.confidence, original.confidence)
        self.assertEqual(len(restored.citations), 1)
        self.assertEqual(restored.citations[0].citation_id, "cite_help_para_10_0")
        self.assertIsNotNone(restored.product_fit_draft)
        self.assertEqual(restored.product_fit_draft.deal_id, 99)
        self.assertTrue(restored.product_fit_draft.is_draft)
        self.assertEqual(restored.product_fit_draft.draft_status, "DRAFT")
        self.assertEqual(len(restored.product_fit_draft.recommended_products), 1)

    def test_request_dto_json_roundtrip(self):
        req = SalesGuidanceRequestDTO(
            query="Tư vấn sản phẩm cho khách hàng giáo dục",
            deal_id=55,
            scope="deal",
            top_k=10,
            min_similarity=0.6,
            include_product_fit=True,
        )
        json_str = req.model_dump_json()
        restored = SalesGuidanceRequestDTO.model_validate_json(json_str)
        self.assertEqual(restored.query, req.query)
        self.assertEqual(restored.deal_id, 55)
        self.assertEqual(restored.scope, "deal")
        self.assertEqual(restored.top_k, 10)
        self.assertEqual(restored.min_similarity, 0.6)
        self.assertTrue(restored.include_product_fit)


class TestPackageIntegrity(unittest.TestCase):
    """Tests that all DTOs and utilities are cleanly exported in agent_runtime.dto."""

    def test_dto_package_reexports(self):
        expected_symbols = [
            "ProductFitStatus",
            "UncertaintyLevel",
            "GuidanceStatus",
            "CitationDTO",
            "SalesGuidanceRequestDTO",
            "ProductFitItemDTO",
            "ProductFitDraftDTO",
            "SalesGuidanceResponseDTO",
            "scrub_pii",
            "validate_clean_string",
        ]
        for sym in expected_symbols:
            self.assertTrue(
                hasattr(dto_pkg, sym),
                f"Symbol '{sym}' should be exported in agent_runtime.dto"
            )
            self.assertIn(
                sym,
                dto_pkg.__all__,
                f"Symbol '{sym}' should be in agent_runtime.dto.__all__"
            )


if __name__ == "__main__":
    unittest.main()
