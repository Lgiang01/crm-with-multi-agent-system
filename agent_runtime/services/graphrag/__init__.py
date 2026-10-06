"""
GraphRAG-lite Ingestion, Extraction, Validation, Retrieval, Citation, and CAS Promotion Services.
Phase 07: GraphRAG-lite Foundation.
"""

from .manifest import (
    SourceManifestAdapter,
    DenylistedSourceError,
    UnauthorizedSourceError,
    GLOBAL_DENYLIST,
    WHITELIST,
)
from .chunking import TextChunker
from .ontology import (
    ENTITY_TYPES,
    RELATION_TYPES,
    ExtractedEntity,
    ExtractedRelation,
    generate_canonical_slug,
)
from .extraction import OntologyExtractor
from .embedding import (
    BaseEmbeddingProvider,
    MockEmbeddingProvider,
    GeminiEmbeddingProvider,
    get_embedding_provider,
)
from .validation import StagingValidationGate
from .promotion import (
    CASPromotionService,
    StagingValidationNotPassedError,
    VersionTokenMismatchError,
)
from .retrieval import (
    build_knowledge_acl_filter,
    is_chunk_accessible_by_actor,
    HybridRetrievalEngine,
    RetrievalContext,
    SubgraphNode,
    SubgraphEdge,
)
from .citation import (
    CitationDTO,
    KnowledgeSynthesisResponseDTO,
    CitationSynthesizer,
)

__all__ = [
    'SourceManifestAdapter',
    'DenylistedSourceError',
    'UnauthorizedSourceError',
    'GLOBAL_DENYLIST',
    'WHITELIST',
    'TextChunker',
    'ENTITY_TYPES',
    'RELATION_TYPES',
    'ExtractedEntity',
    'ExtractedRelation',
    'generate_canonical_slug',
    'OntologyExtractor',
    'BaseEmbeddingProvider',
    'MockEmbeddingProvider',
    'GeminiEmbeddingProvider',
    'get_embedding_provider',
    'StagingValidationGate',
    'CASPromotionService',
    'StagingValidationNotPassedError',
    'VersionTokenMismatchError',
    'build_knowledge_acl_filter',
    'is_chunk_accessible_by_actor',
    'HybridRetrievalEngine',
    'RetrievalContext',
    'SubgraphNode',
    'SubgraphEdge',
    'CitationDTO',
    'KnowledgeSynthesisResponseDTO',
    'CitationSynthesizer',
]
