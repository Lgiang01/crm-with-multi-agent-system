import math
import time
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Set, Tuple

from django.db import connection
from django.db.models import Q

from agent_runtime.models.enums import GraphEntityType, GraphRelationType
from agent_runtime.models.graphrag import GraphRAGChunk, GraphRAGEntity, GraphRAGRelation
from agent_runtime.models.knowledge_index import KnowledgeActivePointer, KnowledgeIndexRun
from agent_runtime.policy.actor_context import ActorContext
from .embedding import BaseEmbeddingProvider, get_embedding_provider


def build_knowledge_acl_filter(actor: ActorContext) -> Q:
    """
    Constructs safe SQL Q-filter objects prior to vector and graph retrieval.
    Enforces INVAR-P07-01: Zero ACL Drift under strict Fail-Closed semantics.
    """
    # Superuser and Superoperator have complete visibility over valid knowledge,
    # but MUST strictly exclude draft and unverified documents.
    if getattr(actor, 'is_superuser', False) or getattr(actor, 'is_superoperator', False):
        return Q(
            source_model__in=['help.paragraph', 'crm.product'],
            is_draft=False,
            is_unverified=False,
        )

    # Regular users (Sales, Operator, Guest):
    # 1. Resolve authorized group IDs from actor context and DB relationships
    group_ids: List[int] = []
    if hasattr(actor, 'group_ids') and actor.group_ids:
        for g in actor.group_ids:
            try:
                group_ids.append(int(g))
            except (ValueError, TypeError):
                pass
    elif hasattr(actor, 'user') and actor.user and hasattr(actor.user, 'groups'):
        group_ids.extend(list(actor.user.groups.values_list('id', flat=True)))

    if getattr(actor, 'department_id', None) is not None:
        try:
            group_ids.append(int(actor.department_id))
        except (ValueError, TypeError):
            pass

    unique_group_ids = sorted(list(set(group_ids)))

    # 2. Access control logic: public chunks OR chunks matching authorized groups
    if unique_group_ids:
        if connection.vendor == 'postgresql':
            group_condition = Q()
            for gid in unique_group_ids:
                group_condition |= Q(allowed_groups__contains=gid) | Q(allowed_groups__contains=[gid])
            acl_condition = Q(is_public=True) | group_condition
        else:
            # SQLite fallback: match JSON integers in stringified array [..., gid, ...]
            group_condition = Q()
            for gid in unique_group_ids:
                group_condition |= Q(allowed_groups__regex=rf'(^|\[|\s|,){gid}(,|\s|\]|$)')
            acl_condition = Q(is_public=True) | group_condition
    else:
        acl_condition = Q(is_public=True)

    # 3. Publishing status invariant
    publishing_condition = Q(
        source_model__in=['help.paragraph', 'crm.product'],
        is_draft=False,
        is_unverified=False,
    )

    return acl_condition & publishing_condition


def is_chunk_accessible_by_actor(chunk: GraphRAGChunk, actor: ActorContext) -> bool:
    """
    In-memory fail-closed ACL verification for a GraphRAGChunk.
    Acts as a defense-in-depth gate.
    """
    if chunk.is_draft or chunk.is_unverified:
        return False
    if chunk.source_model not in ['help.paragraph', 'crm.product']:
        return False
    if getattr(actor, 'is_superuser', False) or getattr(actor, 'is_superoperator', False):
        return True
    if chunk.is_public:
        return True

    allowed = set()
    if isinstance(chunk.allowed_groups, list):
        for g in chunk.allowed_groups:
            try:
                allowed.add(int(g))
            except (ValueError, TypeError):
                pass

    actor_groups = set()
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

    return bool(allowed.intersection(actor_groups))


@dataclass
class SubgraphNode:
    entity_id: str
    name: str
    canonical_slug: str
    entity_type: str
    description: str
    depth: int = 0


@dataclass
class SubgraphEdge:
    relation_id: str
    source_entity_id: str
    target_entity_id: str
    relation_type: str
    weight: float = 1.0
    confidence: float = 1.0


@dataclass
class RetrievalContext:
    chunks: List[GraphRAGChunk]
    entities: List[GraphRAGEntity]
    relations: List[GraphRAGRelation]
    superseded_entities: List[GraphRAGEntity]
    seed_entities: List[GraphRAGEntity]
    chunk_scores: Dict[str, float]
    active_index_run_id: str
    active_version: int
    execution_time_ms: float
    subgraph_nodes: List[SubgraphNode] = field(default_factory=list)
    subgraph_edges: List[SubgraphEdge] = field(default_factory=list)


class HybridRetrievalEngine:
    """
    Hybrid Search Engine combining Pre-retrieval ACL Vector Search with
    1-2 Hop Graph Traversal, Edge ACL Verification, and Policy Supersession Pruning.
    """

    def __init__(self, embedding_provider: Optional[BaseEmbeddingProvider] = None):
        self.embedding_provider = embedding_provider or get_embedding_provider()

    @staticmethod
    def _cosine_similarity(vec_a: List[float], vec_b: List[float]) -> float:
        if not vec_a or not vec_b:
            return 0.0
        dot = sum(x * y for x, y in zip(vec_a, vec_b))
        norm_a = math.sqrt(sum(x * x for x in vec_a))
        norm_b = math.sqrt(sum(y * y for y in vec_b))
        if norm_a <= 1e-12 or norm_b <= 1e-12:
            return 0.0
        val = dot / (norm_a * norm_b)
        return max(-1.0, min(1.0, val))

    def _is_relation_accessible(self, relation: GraphRAGRelation, actor: ActorContext) -> bool:
        """
        An edge in the knowledge graph is traversable IF AND ONLY IF at least one
        of its supporting evidence chunks is accessible to the actor under ACL.
        """
        evidence_chunks = relation.evidence_chunks.all()
        if not evidence_chunks:
            return False
        for chunk in evidence_chunks:
            if is_chunk_accessible_by_actor(chunk, actor):
                return True
        return False

    def retrieve(
        self,
        query_text: str,
        actor: ActorContext,
        scope: str = 'global',
        top_k: int = 5,
        min_similarity: float = 0.5,
        max_hops: int = 2,
    ) -> RetrievalContext:
        """
        Executes end-to-end 4-phase hybrid retrieval:
        1. Pre-retrieval ACL Vector Search
        2. Seed Entities Identification
        3. 1-2 Hop Graph Traversal with Edge ACL & Cycle Guard
        4. Policy Supersession Pruning
        """
        start_time = time.perf_counter()

        # 1. Resolve Active Run from KnowledgeActivePointer
        try:
            pointer = KnowledgeActivePointer.objects.select_related('active_run').get(scope=scope)
            active_run = pointer.active_run
            active_version = pointer.version
        except KnowledgeActivePointer.DoesNotExist:
            return RetrievalContext(
                chunks=[],
                entities=[],
                relations=[],
                superseded_entities=[],
                seed_entities=[],
                chunk_scores={},
                active_index_run_id="",
                active_version=0,
                execution_time_ms=(time.perf_counter() - start_time) * 1000.0,
            )

        clean_query = (query_text or "").strip()
        if not clean_query:
            return RetrievalContext(
                chunks=[],
                entities=[],
                relations=[],
                superseded_entities=[],
                seed_entities=[],
                chunk_scores={},
                active_index_run_id=str(active_run.id),
                active_version=active_version,
                execution_time_ms=(time.perf_counter() - start_time) * 1000.0,
            )

        # -------------------------------------------------------------
        # Phase 1: Pre-retrieval ACL Vector Search
        # -------------------------------------------------------------
        acl_filter = build_knowledge_acl_filter(actor)
        candidate_chunks_qs = GraphRAGChunk.objects.filter(
            index_run=active_run
        ).filter(acl_filter)

        query_vector = self.embedding_provider.embed_text(clean_query)

        scored_chunks: List[Tuple[GraphRAGChunk, float]] = []
        for chunk in candidate_chunks_qs:
            # Double check ACL in Python (defense-in-depth)
            if not is_chunk_accessible_by_actor(chunk, actor):
                continue
            if not chunk.embedding:
                continue
            sim = self._cosine_similarity(query_vector, chunk.embedding)
            if sim >= min_similarity:
                scored_chunks.append((chunk, sim))

        scored_chunks.sort(key=lambda item: item[1], reverse=True)
        top_scored = scored_chunks[:top_k]
        top_chunks = [ch for ch, _ in top_scored]
        chunk_scores = {str(ch.id): sim for ch, sim in top_scored}

        if not top_chunks:
            return RetrievalContext(
                chunks=[],
                entities=[],
                relations=[],
                superseded_entities=[],
                seed_entities=[],
                chunk_scores={},
                active_index_run_id=str(active_run.id),
                active_version=active_version,
                execution_time_ms=(time.perf_counter() - start_time) * 1000.0,
            )

        # -------------------------------------------------------------
        # Phase 2: Seed Entities Identification
        # -------------------------------------------------------------
        top_chunk_ids = [ch.id for ch in top_chunks]
        seed_entities_set: Set[GraphRAGEntity] = set()

        # A. Entities grounded by relations whose evidence chunks overlap with top chunks
        supporting_relations = GraphRAGRelation.objects.filter(
            index_run=active_run,
            evidence_chunks__id__in=top_chunk_ids
        ).select_related('source_entity', 'target_entity').prefetch_related('evidence_chunks')

        for rel in supporting_relations:
            if self._is_relation_accessible(rel, actor):
                seed_entities_set.add(rel.source_entity)
                seed_entities_set.add(rel.target_entity)

        # B. Lexical entity matching for top chunks against active run entities
        all_run_entities = list(active_run.entities.all())
        for ent in all_run_entities:
            ent_name_lower = ent.name.lower()
            ent_slug_lower = ent.canonical_slug.lower()
            for ch in top_chunks:
                ch_text_lower = ch.text_content.lower()
                if ent_slug_lower in ch_text_lower or ent_name_lower in ch_text_lower:
                    seed_entities_set.add(ent)
                    break

        seed_entities = list(seed_entities_set)

        # -------------------------------------------------------------
        # Phase 3: 1-2 Hop Graph Traversal with Edge ACL & Cycle Guard
        # -------------------------------------------------------------
        traversed_entities, traversed_relations = self._traverse_graph(
            active_run=active_run,
            seed_entities=seed_entities,
            actor=actor,
            max_hops=max_hops
        )

        # -------------------------------------------------------------
        # Phase 4: Policy Supersession Pruning
        # -------------------------------------------------------------
        pruned_entities, pruned_relations, superseded_entities = self._prune_superseded(
            entities=traversed_entities,
            relations=traversed_relations
        )

        subgraph_nodes = [
            SubgraphNode(
                entity_id=str(e.id),
                name=e.name,
                canonical_slug=e.canonical_slug,
                entity_type=e.entity_type,
                description=e.description,
                depth=0,
            )
            for e in pruned_entities
        ]
        subgraph_edges = [
            SubgraphEdge(
                relation_id=str(r.id),
                source_entity_id=str(r.source_entity_id),
                target_entity_id=str(r.target_entity_id),
                relation_type=r.relation_type,
                weight=r.weight,
                confidence=r.confidence,
            )
            for r in pruned_relations
        ]

        exec_time = (time.perf_counter() - start_time) * 1000.0

        return RetrievalContext(
            chunks=top_chunks,
            entities=pruned_entities,
            relations=pruned_relations,
            superseded_entities=superseded_entities,
            seed_entities=seed_entities,
            chunk_scores=chunk_scores,
            active_index_run_id=str(active_run.id),
            active_version=active_version,
            execution_time_ms=exec_time,
            subgraph_nodes=subgraph_nodes,
            subgraph_edges=subgraph_edges,
        )

    def _traverse_graph(
        self,
        active_run: KnowledgeIndexRun,
        seed_entities: List[GraphRAGEntity],
        actor: ActorContext,
        max_hops: int = 2
    ) -> Tuple[List[GraphRAGEntity], List[GraphRAGRelation]]:
        """
        Breadth-First Graph Traversal starting from seed entities up to max_hops.
        Guarantees Cycle Guard (no revisited nodes in a branch) and Edge ACL filtering.
        """
        if not seed_entities or max_hops <= 0:
            return seed_entities, []

        visited_entity_ids: Set[Any] = {e.id for e in seed_entities}
        all_entities_dict: Dict[Any, GraphRAGEntity] = {e.id: e for e in seed_entities}
        all_relations_dict: Dict[Any, GraphRAGRelation] = {}

        current_frontier: Set[Any] = {e.id for e in seed_entities}

        active_relations = list(
            GraphRAGRelation.objects.filter(index_run=active_run)
            .select_related('source_entity', 'target_entity')
            .prefetch_related('evidence_chunks')
        )

        adj: Dict[Any, List[Tuple[GraphRAGRelation, GraphRAGEntity]]] = {}
        for r in active_relations:
            if not self._is_relation_accessible(r, actor):
                continue
            src = r.source_entity
            tgt = r.target_entity
            adj.setdefault(src.id, []).append((r, tgt))
            adj.setdefault(tgt.id, []).append((r, src))

        for _ in range(1, max_hops + 1):
            next_frontier: Set[Any] = set()
            for ent_id in current_frontier:
                for rel, neighbor in adj.get(ent_id, []):
                    all_relations_dict[rel.id] = rel
                    if neighbor.id not in visited_entity_ids:
                        visited_entity_ids.add(neighbor.id)
                        all_entities_dict[neighbor.id] = neighbor
                        next_frontier.add(neighbor.id)
            current_frontier = next_frontier
            if not current_frontier:
                break

        return list(all_entities_dict.values()), list(all_relations_dict.values())

    def _prune_superseded(
        self,
        entities: List[GraphRAGEntity],
        relations: List[GraphRAGRelation]
    ) -> Tuple[List[GraphRAGEntity], List[GraphRAGRelation], List[GraphRAGEntity]]:
        """
        Prunes entities superseded by active newer policies via SUPERSEDES relations.
        """
        superseded_entity_ids: Set[Any] = set()
        for rel in relations:
            if rel.relation_type == GraphRelationType.SUPERSEDES:
                # Source entity supersedes Target entity => target is superseded
                superseded_entity_ids.add(rel.target_entity_id)

        superseded_entities = [e for e in entities if e.id in superseded_entity_ids]
        pruned_entities = [e for e in entities if e.id not in superseded_entity_ids]
        pruned_relations = [
            r for r in relations
            if r.source_entity_id not in superseded_entity_ids and r.target_entity_id not in superseded_entity_ids
        ]
        return pruned_entities, pruned_relations, superseded_entities
