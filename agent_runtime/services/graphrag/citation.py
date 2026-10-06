import re
from datetime import datetime, timezone as dt_timezone
from typing import Any, Dict, List, Optional, Set

from django.utils import timezone
from pydantic import BaseModel, ConfigDict, Field, field_validator

from agent_runtime.models.enums import GraphEntityType, GraphRelationType
from agent_runtime.policy.actor_context import ActorContext
from crm.models import Product
from help.models import Paragraph
from .manifest import SourceManifestAdapter
from .retrieval import RetrievalContext


class CitationDTO(BaseModel):
    """
    Canonical Data Transfer Object representing an auditable knowledge citation.
    Enforces strict zero-secret validation and SHA-256 revision integrity.
    """
    model_config = ConfigDict(frozen=True, extra='forbid')

    citation_id: str = Field(
        ...,
        description="Unique citation identifier (e.g. 'cite_help_paragraph_123_0')"
    )
    source_model: str = Field(
        ...,
        pattern=r'^(help\.paragraph|crm\.product)$',
        description="Whitelisted source model identifier."
    )
    source_id: str = Field(
        ...,
        description="Primary key (PK) of source record in CRM database."
    )
    source_revision: str = Field(
        ...,
        min_length=64,
        max_length=64,
        description="SHA-256 canonical hash of the source content at indexing time."
    )
    graph_path: List[str] = Field(
        default_factory=list,
        description="Associated graph traversal nodes/edges path."
    )
    safe_snippet: str = Field(
        ...,
        min_length=1,
        max_length=2000,
        description="Safe text snippet sanitized from PII and confidential secrets."
    )
    verified_at: datetime = Field(
        default_factory=lambda: datetime.now(dt_timezone.utc),
        description="UTC timestamp of real-time database post-verification."
    )
    confidence_score: float = Field(
        default=1.0,
        ge=0.0,
        le=1.0,
        description="Retrieval confidence or cosine similarity score."
    )

    @field_validator('safe_snippet')
    @classmethod
    def validate_no_raw_secrets(cls, value: str) -> str:
        """Ensures safe snippet contains zero sensitive API tokens or passwords."""
        forbidden_substrings = ['bearer ', 'password=', 'secret_key', 'client_secret']
        lower_val = value.lower()
        for s in forbidden_substrings:
            if s in lower_val:
                raise ValueError(f"Snippet contains forbidden sensitive substring: '{s}'")
        return value.strip()


class KnowledgeSynthesisResponseDTO(BaseModel):
    """
    Standard synthesis response contract for GraphRAG-lite.
    Enforces Fail-Closed invariant (INVAR-P07-02: 0.0% Hallucination).
    """
    status: str = Field(
        ...,
        pattern=r'^(GROUNDED_ANSWER|NO_RELEVANT_KNOWLEDGE|HANDOFF_REQUIRED)$',
        description="Outcome status of citation synthesis and evidence verification."
    )
    answer_text: Optional[str] = Field(
        None,
        description="Verified answer text grounded by citations."
    )
    citations: List[CitationDTO] = Field(
        default_factory=list,
        description="Audited list of verified citations."
    )
    reason_code: Optional[str] = Field(
        None,
        description="Reason code when status is NO_RELEVANT_KNOWLEDGE or HANDOFF_REQUIRED."
    )
    generated_at: datetime = Field(
        default_factory=lambda: datetime.now(dt_timezone.utc)
    )


class CitationSynthesizer:
    """
    Synthesizes citations with real-time canonical content hash post-verification,
    PII redaction, policy conflict detection, and fail-closed grounding.
    """

    SECRET_MASKS = [
        (re.compile(r'Bearer\s+[A-Za-z0-9_\-\.=]+', re.IGNORECASE), '[REDACTED_TOKEN]'),
        (re.compile(r'password\s*=\s*[^\s,;]+', re.IGNORECASE), '[REDACTED_CREDENTIAL]'),
        (re.compile(r'secret_key\s*=\s*[^\s,;]+', re.IGNORECASE), '[REDACTED_SECRET]'),
        (re.compile(r'client_secret\s*=\s*[^\s,;]+', re.IGNORECASE), '[REDACTED_SECRET]'),
    ]

    EMAIL_PATTERN = re.compile(r'[\w\.-]+@[\w\.-]+\.\w+')
    PHONE_PATTERN = re.compile(
        r'(?:\+?84|0)(?:3[2-9]|5[689]|7[06-9]|8[1-9]|9[0-9])[0-9]{7}\b|\b\d{3}[-.]?\d{3}[-.]?\d{4}\b'
    )

    @classmethod
    def redact_pii(cls, text: str) -> str:
        """
        Redacts emails, phone numbers, and raw credential tokens from free text snippets.
        """
        if not text:
            return ""

        clean = text
        for pat, mask in cls.SECRET_MASKS:
            clean = pat.sub(mask, clean)

        clean = cls.EMAIL_PATTERN.sub('[REDACTED_EMAIL]', clean)
        clean = cls.PHONE_PATTERN.sub('[REDACTED_PHONE]', clean)

        # Residual sanitization pass
        for s in ['bearer ', 'password=', 'secret_key', 'client_secret']:
            if s in clean.lower():
                clean = re.sub(re.escape(s), '[REDACTED]', clean, flags=re.IGNORECASE)

        return clean.strip()

    def verify_and_synthesize(
        self,
        retrieval_context: RetrievalContext,
        actor: ActorContext
    ) -> KnowledgeSynthesisResponseDTO:
        """
        Executes real-time database post-verification on candidate chunks:
        1. Fetch live records from DB (Paragraph or Product).
        2. Verify existence and non-draft/active publication status.
        3. Verify actor ACL on live database record.
        4. Recompute canonical SHA-256 hash. If mismatch -> Discard (Stale Revision).
        5. Redact PII in snippets.
        6. Fail-closed: if 0 verified citations -> NO_RELEVANT_KNOWLEDGE.
        7. If unresolved policy conflict -> HANDOFF_REQUIRED.
        """
        if not retrieval_context.chunks:
            return KnowledgeSynthesisResponseDTO(
                status="NO_RELEVANT_KNOWLEDGE",
                citations=[],
                reason_code="NO_RELEVANT_CHUNKS"
            )

        verified_citations: List[CitationDTO] = []
        is_admin_or_superoperator = (
            getattr(actor, 'is_superuser', False) or getattr(actor, 'is_superoperator', False)
        )

        actor_group_ids: Set[int] = set()
        if hasattr(actor, 'group_ids') and actor.group_ids:
            for g in actor.group_ids:
                try:
                    actor_group_ids.add(int(g))
                except (ValueError, TypeError):
                    pass
        elif hasattr(actor, 'user') and actor.user and hasattr(actor.user, 'groups'):
            actor_group_ids.update(actor.user.groups.values_list('id', flat=True))

        actor_dept_id = getattr(actor, 'department_id', None)

        for chunk in retrieval_context.chunks:
            src_model = chunk.source_model
            src_id = chunk.source_id
            idx_revision = chunk.source_revision

            # -------------------------------------------------------------
            # 1. Post-Verification for help.Paragraph
            # -------------------------------------------------------------
            if src_model == 'help.paragraph':
                try:
                    para = Paragraph.objects.prefetch_related('groups').get(id=src_id)
                except (Paragraph.DoesNotExist, ValueError):
                    # Record deleted -> Discard immediately
                    continue

                if para.draft or para.verification_required:
                    # Switched to draft / unverified -> Discard
                    continue

                # Live ACL check
                if not is_admin_or_superoperator:
                    para_groups = set(para.groups.values_list('id', flat=True))
                    if para_groups and not para_groups.intersection(actor_group_ids):
                        # Actor lacks group authorization on live record
                        continue

                # Canonical Content Hash Match
                live_hash = SourceManifestAdapter.calculate_paragraph_hash(para)
                if live_hash != idx_revision:
                    # Content updated after index build (stale revision) -> Discard
                    continue

                content_text = (para.content or para.title or "").strip()
                if not content_text:
                    content_text = f"Paragraph {para.id}"
                snippet = self.redact_pii(content_text[:400])

                # Discard chunks belonging exclusively to superseded entities
                if retrieval_context.superseded_entities:
                    is_superseded = False
                    for se in retrieval_context.superseded_entities:
                        if se.canonical_slug in snippet.lower() or se.name.lower() in snippet.lower():
                            if not any(ae.canonical_slug in snippet.lower() or ae.name.lower() in snippet.lower() for ae in retrieval_context.entities):
                                is_superseded = True
                                break
                    if is_superseded:
                        continue

                # Build graph path for this chunk
                graph_path = [
                    f"{e.entity_type}:{e.canonical_slug}"
                    for e in retrieval_context.entities
                    if e.canonical_slug in snippet.lower() or e.name.lower() in snippet.lower()
                ]

                score = retrieval_context.chunk_scores.get(str(chunk.id), 1.0)

                verified_citations.append(
                    CitationDTO(
                        citation_id=f"cite_para_{para.id}_{chunk.chunk_index}",
                        source_model="help.paragraph",
                        source_id=str(para.id),
                        source_revision=live_hash,
                        graph_path=graph_path,
                        safe_snippet=snippet,
                        verified_at=timezone.now(),
                        confidence_score=max(0.0, min(1.0, float(score))),
                    )
                )

            # -------------------------------------------------------------
            # 2. Post-Verification for crm.Product
            # -------------------------------------------------------------
            elif src_model == 'crm.product':
                try:
                    prod = Product.objects.select_related('department', 'currency').get(id=src_id)
                except (Product.DoesNotExist, ValueError):
                    # Product deleted -> Discard
                    continue

                if not prod.on_sale:
                    # Product decommissioned / off sale -> Discard
                    continue

                # Live ACL check for product department
                if not is_admin_or_superoperator and prod.department_id:
                    if actor_dept_id != prod.department_id and prod.department_id not in actor_group_ids:
                        continue

                # Canonical Content Hash Match
                live_hash = SourceManifestAdapter.calculate_product_hash(prod)
                if live_hash != idx_revision:
                    # Product modified after index build -> Discard
                    continue

                desc_part = f"\n{prod.description}" if prod.description else ""
                content_repr = f"{prod.name}{desc_part} Price: {prod.price} {prod.currency}".strip()
                snippet = self.redact_pii(content_repr[:400])

                graph_path = [
                    f"{e.entity_type}:{e.canonical_slug}"
                    for e in retrieval_context.entities
                    if e.canonical_slug in snippet.lower() or e.name.lower() in snippet.lower()
                ]

                score = retrieval_context.chunk_scores.get(str(chunk.id), 1.0)

                verified_citations.append(
                    CitationDTO(
                        citation_id=f"cite_prod_{prod.id}_{chunk.chunk_index}",
                        source_model="crm.product",
                        source_id=str(prod.id),
                        source_revision=live_hash,
                        graph_path=graph_path,
                        safe_snippet=snippet,
                        verified_at=timezone.now(),
                        confidence_score=max(0.0, min(1.0, float(score))),
                    )
                )

        # -------------------------------------------------------------
        # Fail-Closed Rule 1: Zero Verified Citations
        # -------------------------------------------------------------
        if not verified_citations:
            return KnowledgeSynthesisResponseDTO(
                status="NO_RELEVANT_KNOWLEDGE",
                citations=[],
                reason_code="NO_VERIFIED_EVIDENCE"
            )

        # -------------------------------------------------------------
        # Fail-Closed Rule 2: Ambiguous Unresolved Policy Conflict
        # -------------------------------------------------------------
        policy_entities = [
            e for e in retrieval_context.entities
            if e.entity_type == GraphEntityType.POLICY
        ]

        if len(policy_entities) >= 2:
            policy_ids = {p.id for p in policy_entities}
            has_supersedes_resolution = any(
                r.relation_type == GraphRelationType.SUPERSEDES
                and (r.source_entity_id in policy_ids or r.target_entity_id in policy_ids)
                for r in retrieval_context.relations
            )
            if not has_supersedes_resolution:
                return KnowledgeSynthesisResponseDTO(
                    status="HANDOFF_REQUIRED",
                    citations=verified_citations,
                    reason_code="POLICY_CONFLICT"
                )

        return KnowledgeSynthesisResponseDTO(
            status="GROUNDED_ANSWER",
            citations=verified_citations,
            reason_code=None
        )
