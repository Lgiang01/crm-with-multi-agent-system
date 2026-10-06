"""
Phase 09 WP3: Citation Revalidation Gate Service.
Enforces INVAR-P09-02: Real-time Database Post-Verification and Fail-Closed Grounding.

Inspects candidate CitationDTOs against live database records (help.Paragraph and crm.Product):
1. Verifies live record existence (deleted records discarded as stale).
2. Verifies publication status (is_draft=False, is_unverified=False, prod.on_sale=True).
3. Verifies live ACL for actor (Paragraph groups and Product department).
4. Recomputes live SHA-256 canonical content hash via SourceManifestAdapter.
   Mismatch indicates stale revision drift -> discarded into stale_citations.
5. Prunes superseded policies via SUPERSEDES relations.
6. Detects unresolved policy conflicts (conflict_detected=True).
7. Scrubs PII and credentials from safe snippets.
"""

import logging
from typing import Any, Dict, List, Optional, Set, Tuple

from django.utils import timezone

from agent_runtime.dto.sales_guidance_dtos import CitationDTO, scrub_pii
from agent_runtime.models.enums import GraphEntityType, GraphRelationType
from agent_runtime.models.graphrag import GraphRAGEntity, GraphRAGRelation
from agent_runtime.policy.actor_context import ActorContext
from agent_runtime.services.graphrag.manifest import SourceManifestAdapter
from crm.models import Product
from help.models import Paragraph

logger = logging.getLogger(__name__)


class CitationRevalidationGate:
    """
    Real-time database verification gate for knowledge citations.
    Audits live database integrity, access authorization, and SHA-256 hash parity.
    """

    @classmethod
    def _resolve_actor_groups(cls, actor: ActorContext) -> Set[int]:
        """Resolves integer group IDs from ActorContext."""
        actor_groups: Set[int] = set()
        if hasattr(actor, 'group_ids') and actor.group_ids:
            for g in actor.group_ids:
                try:
                    actor_groups.add(int(g))
                except (ValueError, TypeError):
                    pass
        elif hasattr(actor, 'user') and actor.user and hasattr(actor.user, 'groups'):
            actor_groups.update(actor.user.groups.values_list('id', flat=True))

        if getattr(actor, 'department_id', None) is not None:
            try:
                actor_groups.add(int(actor.department_id))
            except (ValueError, TypeError):
                pass

        return actor_groups

    def revalidate(
        self,
        citations: List[CitationDTO],
        actor: ActorContext,
        relations: Optional[List[Any]] = None,
        entities: Optional[List[Any]] = None,
    ) -> Tuple[List[CitationDTO], List[CitationDTO], bool]:
        """
        Executes real-time verification of candidate citations against the live database.

        Args:
            citations: List of candidate CitationDTOs to audit.
            actor: Server-derived ActorContext.
            relations: Optional list of GraphRAGRelation objects or relation dicts.
            entities: Optional list of GraphRAGEntity objects or entity dicts.

        Returns:
            Tuple of:
            - valid_citations: List[CitationDTO] that passed all checks.
            - stale_citations: List[CitationDTO] that failed verification (stale, deleted, draft, revoked).
            - conflict_detected: bool indicating whether an unresolved policy conflict exists.
        """
        if not citations:
            return [], [], False

        valid_citations: List[CitationDTO] = []
        stale_citations: List[CitationDTO] = []

        is_admin_or_superoperator = (
            getattr(actor, 'is_superuser', False)
            or getattr(actor, 'is_superoperator', False)
            or getattr(actor, 'is_chief', False)
        )
        actor_groups = self._resolve_actor_groups(actor)
        actor_dept_id = getattr(actor, 'department_id', None)

        candidate_records: List[Tuple[CitationDTO, Any, str]] = []

        for citation in citations:
            src_model = citation.source_model
            src_id = str(citation.source_id)
            idx_revision = citation.source_revision

            # -----------------------------------------------------------------
            # 1. Audit help.Paragraph
            # -----------------------------------------------------------------
            if src_model == 'help.paragraph':
                try:
                    para = Paragraph.objects.prefetch_related('groups').get(id=src_id)
                except (Paragraph.DoesNotExist, ValueError):
                    logger.info("Citation %s discarded: help.Paragraph %s not found (deleted).", citation.citation_id, src_id)
                    stale_citations.append(citation)
                    continue

                # Check publication status
                if para.draft or para.verification_required:
                    logger.info("Citation %s discarded: help.Paragraph %s is draft or unverified.", citation.citation_id, src_id)
                    stale_citations.append(citation)
                    continue

                # Check live ACL
                if not is_admin_or_superoperator:
                    para_groups = set(para.groups.values_list('id', flat=True))
                    if para_groups and not para_groups.intersection(actor_groups):
                        logger.info("Citation %s discarded: actor lacks group permission on Paragraph %s.", citation.citation_id, src_id)
                        stale_citations.append(citation)
                        continue

                # Canonical SHA-256 hash match
                live_hash = SourceManifestAdapter.calculate_paragraph_hash(para)
                if live_hash != idx_revision:
                    logger.info("Citation %s discarded: STALE_REVISION drift on Paragraph %s (live=%s, idx=%s).",
                                citation.citation_id, src_id, live_hash, idx_revision)
                    stale_citations.append(citation)
                    continue

                # PII and credentials scrubbing
                raw_snippet = citation.safe_snippet or (para.content or para.title or f"Paragraph {para.id}")
                clean_snippet = scrub_pii(raw_snippet)
                if not clean_snippet:
                    clean_snippet = f"Paragraph {para.id}"

                updated_citation = CitationDTO(
                    citation_id=citation.citation_id,
                    source_model="help.paragraph",
                    source_id=str(para.id),
                    source_revision=live_hash,
                    graph_path=list(citation.graph_path),
                    safe_snippet=clean_snippet,
                    verified_at=timezone.now(),
                    confidence_score=citation.confidence_score,
                )
                candidate_records.append((updated_citation, para, 'help.paragraph'))

            # -----------------------------------------------------------------
            # 2. Audit crm.Product
            # -----------------------------------------------------------------
            elif src_model == 'crm.product':
                try:
                    prod = Product.objects.select_related('department', 'currency').get(id=src_id)
                except (Product.DoesNotExist, ValueError):
                    logger.info("Citation %s discarded: crm.Product %s not found (deleted).", citation.citation_id, src_id)
                    stale_citations.append(citation)
                    continue

                # Check publication / on_sale status
                if not prod.on_sale:
                    logger.info("Citation %s discarded: crm.Product %s is not on_sale.", citation.citation_id, src_id)
                    stale_citations.append(citation)
                    continue

                # Check live department ACL
                if not is_admin_or_superoperator and prod.department_id:
                    if actor_dept_id != prod.department_id and prod.department_id not in actor_groups:
                        logger.info("Citation %s discarded: actor lacks department permission on Product %s.", citation.citation_id, src_id)
                        stale_citations.append(citation)
                        continue

                # Canonical SHA-256 hash match
                live_hash = SourceManifestAdapter.calculate_product_hash(prod)
                if live_hash != idx_revision:
                    logger.info("Citation %s discarded: STALE_REVISION drift on Product %s (live=%s, idx=%s).",
                                citation.citation_id, src_id, live_hash, idx_revision)
                    stale_citations.append(citation)
                    continue

                # PII scrubbing
                desc_part = f"\n{prod.description}" if prod.description else ""
                fallback_repr = f"{prod.name}{desc_part} Price: {prod.price} {prod.currency}".strip()
                raw_snippet = citation.safe_snippet or fallback_repr
                clean_snippet = scrub_pii(raw_snippet)
                if not clean_snippet:
                    clean_snippet = f"Product {prod.id}: {prod.name}"

                updated_citation = CitationDTO(
                    citation_id=citation.citation_id,
                    source_model="crm.product",
                    source_id=str(prod.id),
                    source_revision=live_hash,
                    graph_path=list(citation.graph_path),
                    safe_snippet=clean_snippet,
                    verified_at=timezone.now(),
                    confidence_score=citation.confidence_score,
                )
                candidate_records.append((updated_citation, prod, 'crm.product'))

            else:
                # Disallow unwhitelisted models
                logger.warning("Citation %s discarded: unwhitelisted model %s.", citation.citation_id, src_model)
                stale_citations.append(citation)

        # ---------------------------------------------------------------------
        # 3. Policy Supersession Pruning & Conflict Detection
        # ---------------------------------------------------------------------
        all_relations = relations or []
        supersedes_pairs: List[Tuple[Any, Any]] = []

        for rel in all_relations:
            r_type = getattr(rel, 'relation_type', None) or (rel.get('relation_type') if isinstance(rel, dict) else None)
            if r_type in (GraphRelationType.SUPERSEDES, 'SUPERSEDES'):
                src_ent = getattr(rel, 'source_entity', None) or (rel.get('source_entity') if isinstance(rel, dict) else None)
                tgt_ent = getattr(rel, 'target_entity', None) or (rel.get('target_entity') if isinstance(rel, dict) else None)
                if src_ent and tgt_ent:
                    supersedes_pairs.append((src_ent, tgt_ent))

        # Check which candidate citations are superseded
        superseded_slugs_or_ids: Set[str] = set()
        for src_ent, tgt_ent in supersedes_pairs:
            tgt_slug = getattr(tgt_ent, 'canonical_slug', None) or (tgt_ent.get('canonical_slug') if isinstance(tgt_ent, dict) else str(tgt_ent))
            tgt_name = getattr(tgt_ent, 'name', None) or (tgt_ent.get('name') if isinstance(tgt_ent, dict) else "")
            tgt_id = str(getattr(tgt_ent, 'id', ''))
            if tgt_slug:
                superseded_slugs_or_ids.add(tgt_slug.lower())
            if tgt_name:
                superseded_slugs_or_ids.add(tgt_name.lower())
            if tgt_id:
                superseded_slugs_or_ids.add(tgt_id)

        for cite, record, model_name in candidate_records:
            # Check if this citation is superseded
            is_superseded = False
            for slug in superseded_slugs_or_ids:
                if any(slug in p.lower() for p in cite.graph_path) or slug in cite.safe_snippet.lower():
                    is_superseded = True
                    break

            if is_superseded:
                logger.info("Citation %s pruned: superseded by active policy.", cite.citation_id)
                stale_citations.append(cite)
            else:
                valid_citations.append(cite)

        # ---------------------------------------------------------------------
        # 4. Conflict Detection
        # ---------------------------------------------------------------------
        conflict_detected = False
        all_entities = entities or []
        policy_entities = [
            e for e in all_entities
            if (getattr(e, 'entity_type', None) in (GraphEntityType.POLICY, 'POLICY')
                or (isinstance(e, dict) and e.get('entity_type') in (GraphEntityType.POLICY, 'POLICY')))
        ]

        # Check explicit conflict relations
        for rel in all_relations:
            r_type = getattr(rel, 'relation_type', None) or (rel.get('relation_type') if isinstance(rel, dict) else None)
            if r_type in ('CONFLICTS_WITH', 'CONTRADICTS', 'MUTUALLY_EXCLUSIVE'):
                conflict_detected = True
                break

        # Check policy topic overlap / variant divergence without supersedes
        if not conflict_detected and len(policy_entities) >= 2:
            import re

            def _extract_policy_root(ent: Any) -> Tuple[str, str]:
                slug = (getattr(ent, 'canonical_slug', None) or (ent.get('canonical_slug') if isinstance(ent, dict) else '')).lower().strip()
                name = (getattr(ent, 'name', None) or (ent.get('name') if isinstance(ent, dict) else '')).lower().strip()
                slug_root = re.sub(r'[-_](v?\d+|[a-z])$', '', slug)
                slug_root = re.sub(r'^(pol|policy)[-_]', '', slug_root)
                name_clean = re.sub(r'\b(policy|chính sách|quy định)\b', '', name)
                name_root = re.sub(r'\b(v?\d+|[a-z])\b$', '', name_clean).strip()
                return slug_root, name_root

            for i in range(len(policy_entities)):
                if conflict_detected:
                    break
                p1 = policy_entities[i]
                s1, n1 = _extract_policy_root(p1)
                slug1 = (getattr(p1, 'canonical_slug', None) or (p1.get('canonical_slug') if isinstance(p1, dict) else '')).lower()
                name1 = (getattr(p1, 'name', None) or (p1.get('name') if isinstance(p1, dict) else '')).lower()

                if 'conflict' in slug1 or 'conflict' in name1 or 'mâu thuẫn' in name1:
                    conflict_detected = True
                    break

                for j in range(i + 1, len(policy_entities)):
                    p2 = policy_entities[j]
                    s2, n2 = _extract_policy_root(p2)
                    slug2 = (getattr(p2, 'canonical_slug', None) or (p2.get('canonical_slug') if isinstance(p2, dict) else '')).lower()
                    name2 = (getattr(p2, 'name', None) or (p2.get('name') if isinstance(p2, dict) else '')).lower()

                    if 'conflict' in slug2 or 'conflict' in name2 or 'mâu thuẫn' in name2:
                        conflict_detected = True
                        break

                    same_slug_root = bool(s1 and s2 and s1 == s2 and len(s1) >= 3)
                    same_name_root = bool(n1 and n2 and n1 == n2 and len(n1) >= 3)
                    if same_slug_root or same_name_root:
                        pair_superseded = False
                        for src, tgt in supersedes_pairs:
                            src_slug = (getattr(src, 'canonical_slug', None) or (src.get('canonical_slug') if isinstance(src, dict) else '')).lower()
                            tgt_slug = (getattr(tgt, 'canonical_slug', None) or (tgt.get('canonical_slug') if isinstance(tgt, dict) else '')).lower()
                            if (src_slug in (slug1, slug2)) and (tgt_slug in (slug1, slug2)):
                                pair_superseded = True
                                break
                        if not pair_superseded:
                            conflict_detected = True
                            break

        return valid_citations, stale_citations, conflict_detected

    def __call__(
        self,
        citations: List[CitationDTO],
        actor: ActorContext,
        relations: Optional[List[Any]] = None,
        entities: Optional[List[Any]] = None,
    ) -> Tuple[List[CitationDTO], List[CitationDTO], bool]:
        """Convenience callable delegating to revalidate."""
        return self.revalidate(citations, actor, relations=relations, entities=entities)
