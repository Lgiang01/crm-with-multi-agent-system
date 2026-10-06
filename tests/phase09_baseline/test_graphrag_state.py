"""
Phase 09 Baseline Characterisation Tests: GraphRAG Retrieval and Citation Contracts.
Captures the Phase 07 GraphRAG retrieval context, citation verification, and synthesis contracts
BEFORE Phase 09 Cited Sales Guidance integrates them into the sales copilot flow.
"""

from datetime import datetime, timezone as dt_timezone
from unittest.mock import MagicMock, patch
from django.test import SimpleTestCase
from pydantic import ValidationError

from help.models import Paragraph
from agent_runtime.models.enums import GraphEntityType, GraphRelationType
from agent_runtime.models.graphrag import GraphRAGEntity, GraphRAGRelation
from agent_runtime.policy.actor_context import ActorContext
from agent_runtime.services.graphrag.citation import (
    CitationDTO,
    CitationSynthesizer,
    KnowledgeSynthesisResponseDTO,
)
from agent_runtime.services.graphrag.retrieval import (
    RetrievalContext,
    SubgraphEdge,
    SubgraphNode,
    build_knowledge_acl_filter,
)


class TestPhase09GraphRAGStateBaseline(SimpleTestCase):
    """
    Characterisation tests capturing the retrieval and citation contracts established in Phase 07.
    Ensures that Phase 09 relies on verified DTOs, fail-closed synthesis, and PII masking.
    """

    def test_retrieval_context_dataclass_contract(self):
        """Verify RetrievalContext dataclass structure, fields, and defaults."""
        node = SubgraphNode(
            entity_id="ent-1",
            name="Enterprise SLA Policy",
            canonical_slug="enterprise-sla",
            entity_type="POLICY",
            description="Enterprise response guarantees",
            depth=0,
        )
        edge = SubgraphEdge(
            relation_id="rel-1",
            source_entity_id="ent-1",
            target_entity_id="ent-2",
            relation_type="GOVERNS",
            weight=1.0,
            confidence=0.95,
        )
        context = RetrievalContext(
            chunks=[],
            entities=[],
            relations=[],
            superseded_entities=[],
            seed_entities=[],
            chunk_scores={"chunk-1": 0.88},
            active_index_run_id="run-12345",
            active_version="v1",
            execution_time_ms=12.5,
            subgraph_nodes=[node],
            subgraph_edges=[edge],
        )

        self.assertEqual(context.active_index_run_id, "run-12345")
        self.assertEqual(context.active_version, "v1")
        self.assertEqual(context.chunk_scores["chunk-1"], 0.88)
        self.assertEqual(len(context.subgraph_nodes), 1)
        self.assertEqual(len(context.subgraph_edges), 1)
        self.assertEqual(context.subgraph_nodes[0].canonical_slug, "enterprise-sla")

    def test_citation_dto_pydantic_contract_and_immutability(self):
        """
        Verify CitationDTO strict schema: frozen=True, extra='forbid',
        whitelisted source_models, 64-char revision hash, and secret validator.
        """
        valid_sha256 = "a" * 64
        dto = CitationDTO(
            citation_id="cite_help_paragraph_42_0",
            source_model="help.paragraph",
            source_id="42",
            source_revision=valid_sha256,
            graph_path=["POLICY:enterprise-sla"],
            safe_snippet="Enterprise support provides 99.9% uptime SLA.",
            confidence_score=0.92,
        )

        self.assertEqual(dto.source_model, "help.paragraph")
        self.assertEqual(dto.source_id, "42")
        self.assertEqual(dto.source_revision, valid_sha256)
        self.assertEqual(dto.confidence_score, 0.92)

        # Frozen immutability check
        with self.assertRaises(ValidationError):
            dto.source_id = "99"  # type: ignore

        # Extra fields forbidden check
        with self.assertRaises(ValidationError):
            CitationDTO(
                citation_id="cite_invalid",
                source_model="help.paragraph",
                source_id="42",
                source_revision=valid_sha256,
                safe_snippet="Valid snippet",
                unauthorized_extra_field="malicious",  # type: ignore
            )

        # Whitelisted source_model validation (reject non-whitelisted models like crm.deal)
        with self.assertRaises(ValidationError):
            CitationDTO(
                citation_id="cite_invalid_model",
                source_model="crm.deal",  # type: ignore
                source_id="42",
                source_revision=valid_sha256,
                safe_snippet="Valid snippet",
            )

        # 64-char sha256 revision validation
        with self.assertRaises(ValidationError):
            CitationDTO(
                citation_id="cite_invalid_hash",
                source_model="help.paragraph",
                source_id="42",
                source_revision="short_hash",  # Not 64 chars
                safe_snippet="Valid snippet",
            )

    def test_citation_dto_secret_masking_validator(self):
        """Verify CitationDTO rejects snippets containing leaked raw credentials."""
        valid_sha256 = "b" * 64
        forbidden_snippets = [
            "User auth token: Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9",
            "Database connection password=SuperSecretPassword123!",
            "Application secret_key=ab3950284758201",
            "OAuth client_secret=secret_xyz_999",
        ]
        for bad_snippet in forbidden_snippets:
            with self.subTest(snippet=bad_snippet):
                with self.assertRaises(ValidationError):
                    CitationDTO(
                        citation_id="cite_leak",
                        source_model="crm.product",
                        source_id="10",
                        source_revision=valid_sha256,
                        safe_snippet=bad_snippet,
                    )

    def test_knowledge_synthesis_response_dto_contract(self):
        """
        Verify KnowledgeSynthesisResponseDTO status enum and fail-closed structure.
        """
        resp = KnowledgeSynthesisResponseDTO(
            status="GROUNDED_ANSWER",
            answer_text="Enterprise plan includes SLA 99.9% [cite_1].",
            citations=[],
        )
        self.assertEqual(resp.status, "GROUNDED_ANSWER")

        # Invalid status rejection
        with self.assertRaises(ValidationError):
            KnowledgeSynthesisResponseDTO(
                status="HALLUCINATED_GUESS",  # Not in whitelisted pattern
                answer_text="Invalid",
            )

    def test_citation_synthesizer_pii_and_secret_redaction(self):
        """Verify CitationSynthesizer sanitizes phone numbers, emails, and auth tokens."""
        synthesizer = CitationSynthesizer()
        raw_text = (
            "Liên hệ sales: 0912345678 hoặc email alice@axiomcrm.com. "
            "Header auth: Bearer tok_12345abcde với password=secret123."
        )
        redacted = synthesizer.redact_pii(raw_text)

        self.assertNotIn("0912345678", redacted)
        self.assertIn("[REDACTED_PHONE]", redacted)
        self.assertNotIn("alice@axiomcrm.com", redacted)
        self.assertIn("[REDACTED_EMAIL]", redacted)
        self.assertNotIn("tok_12345abcde", redacted)
        self.assertIn("[REDACTED_TOKEN]", redacted)
        self.assertNotIn("secret123", redacted)
        self.assertIn("[REDACTED_CREDENTIAL]", redacted)

    def test_citation_synthesizer_fail_closed_zero_chunks(self):
        """
        INVAR-P07-02: Empty candidate chunks must yield NO_RELEVANT_KNOWLEDGE with NO_RELEVANT_CHUNKS.
        """
        synthesizer = CitationSynthesizer()
        empty_retrieval = RetrievalContext(
            chunks=[],
            entities=[],
            relations=[],
            superseded_entities=[],
            seed_entities=[],
            chunk_scores={},
            active_index_run_id="run-zero",
            active_version="v1",
            execution_time_ms=5.0,
            subgraph_nodes=[],
            subgraph_edges=[],
        )
        actor = ActorContext(user=None, user_id=1, department_id=None, is_superuser=True)
        response = synthesizer.verify_and_synthesize(empty_retrieval, actor)

        self.assertEqual(response.status, "NO_RELEVANT_KNOWLEDGE")
        self.assertEqual(response.reason_code, "NO_RELEVANT_CHUNKS")
        self.assertEqual(len(response.citations), 0)

    @patch("agent_runtime.services.graphrag.citation.Paragraph.objects")
    def test_citation_synthesizer_fail_closed_zero_verified_citations(self, mock_para_mgr):
        """
        When chunks exist but live DB records are deleted, return NO_RELEVANT_KNOWLEDGE with NO_VERIFIED_EVIDENCE.
        """
        mock_para_mgr.prefetch_related.return_value.get.side_effect = Paragraph.DoesNotExist
        synthesizer = CitationSynthesizer()
        valid_sha256 = "d" * 64

        class DummyChunk:
            id = "chunk-1"
            chunk_index = 0
            source_model = "help.paragraph"
            source_id = "999"
            source_revision = valid_sha256
            is_draft = False
            is_unverified = False
            is_public = True
            allowed_groups = []

        retrieval_ctx = RetrievalContext(
            chunks=[DummyChunk()],  # type: ignore
            entities=[],
            relations=[],
            superseded_entities=[],
            seed_entities=[],
            chunk_scores={"chunk-1": 0.95},
            active_index_run_id="run-empty-evidence",
            active_version="v1",
            execution_time_ms=4.0,
            subgraph_nodes=[],
            subgraph_edges=[],
        )
        actor = ActorContext(user=None, user_id=1, department_id=None, is_superuser=True)
        response = synthesizer.verify_and_synthesize(retrieval_ctx, actor)

        self.assertEqual(response.status, "NO_RELEVANT_KNOWLEDGE")
        self.assertEqual(response.reason_code, "NO_VERIFIED_EVIDENCE")
        self.assertEqual(len(response.citations), 0)

    @patch("agent_runtime.services.graphrag.citation.SourceManifestAdapter.calculate_paragraph_hash")
    @patch("agent_runtime.services.graphrag.citation.Paragraph.objects")
    def test_citation_synthesizer_fail_closed_unresolved_policy_conflict(self, mock_para_mgr, mock_hash):
        """
        When two contradictory policies exist without a SUPERSEDES edge,
        synthesizer must return HANDOFF_REQUIRED with POLICY_CONFLICT.
        """
        valid_sha256 = "c" * 64
        mock_hash.return_value = valid_sha256

        mock_para = MagicMock()
        mock_para.id = 1
        mock_para.content = "Policy paragraph statement."
        mock_para.draft = False
        mock_para.verification_required = False
        mock_para_mgr.prefetch_related.return_value.get.return_value = mock_para

        synthesizer = CitationSynthesizer()
        policy_1 = GraphRAGEntity(
            id=101,
            name="Policy 2024",
            canonical_slug="policy-2024",
            entity_type=GraphEntityType.POLICY,
        )
        policy_2 = GraphRAGEntity(
            id=102,
            name="Policy 2026",
            canonical_slug="policy-2026",
            entity_type=GraphEntityType.POLICY,
        )

        class DummyChunk:
            id = "chunk-1"
            chunk_index = 0
            source_model = "help.paragraph"
            source_id = "1"
            source_revision = valid_sha256
            is_draft = False
            is_unverified = False
            is_public = True
            allowed_groups = []

        retrieval_ctx = RetrievalContext(
            chunks=[DummyChunk()],  # type: ignore
            entities=[policy_1, policy_2],
            relations=[],  # No SUPERSEDES relation resolving conflict
            superseded_entities=[],
            seed_entities=[policy_1, policy_2],
            chunk_scores={"chunk-1": 0.95},
            active_index_run_id="run-conflict",
            active_version="v1",
            execution_time_ms=6.0,
            subgraph_nodes=[],
            subgraph_edges=[],
        )
        actor = ActorContext(user=None, user_id=1, department_id=None, is_superuser=True)

        response = synthesizer.verify_and_synthesize(retrieval_ctx, actor)
        self.assertEqual(response.status, "HANDOFF_REQUIRED")
        self.assertEqual(response.reason_code, "POLICY_CONFLICT")
        self.assertEqual(len(response.citations), 1)

    def test_knowledge_acl_filter_fail_closed_invariants(self):
        """
        Verify build_knowledge_acl_filter enforces fail-closed exclusion of drafts,
        unverified items, and enforces source_model whitelist.
        """
        # Superuser actor
        super_actor = ActorContext(user=None, user_id=1, department_id=None, is_superuser=True)
        q_super = build_knowledge_acl_filter(super_actor)
        super_q_str = str(q_super)
        self.assertIn("is_draft', False)", super_q_str)
        self.assertIn("is_unverified', False)", super_q_str)
        self.assertIn("source_model__in", super_q_str)

        # Regular user actor without department
        reg_actor = ActorContext(user=None, user_id=2, department_id=None, is_superuser=False)
        q_reg = build_knowledge_acl_filter(reg_actor)
        reg_q_str = str(q_reg)
        self.assertIn("is_draft', False)", reg_q_str)
        self.assertIn("is_unverified', False)", reg_q_str)
        self.assertIn("is_public', True)", reg_q_str)
