from dataclasses import dataclass, field
from typing import List, Optional
from django.utils.text import slugify

from agent_runtime.models.enums import GraphEntityType, GraphRelationType

# Re-export enums for convenient access within graphrag package
ENTITY_TYPES = GraphEntityType
RELATION_TYPES = GraphRelationType


def generate_canonical_slug(name: str) -> str:
    """
    Generates a canonical URL/database-safe slug for an entity name.
    Preserves alphanumeric identity and falls back safely if non-ascii conversion yields empty string.
    """
    if not name or not name.strip():
        return 'unnamed-entity'
    
    slug = slugify(name.strip())
    if not slug:
        # Fallback allowing unicode characters or fallback to clean ascii hex
        slug = slugify(name.strip(), allow_unicode=True)
    if not slug:
        slug = f"entity-{hash(name) & 0xffffffff:08x}"
    return slug.lower()[:255]


@dataclass
class ExtractedEntity:
    name: str
    entity_type: str
    canonical_slug: str = field(default='')
    description: str = field(default='')

    def __post_init__(self):
        if not self.canonical_slug:
            self.canonical_slug = generate_canonical_slug(self.name)
        # Normalize entity type to enum value if possible
        if hasattr(self.entity_type, 'value'):
            self.entity_type = self.entity_type.value


@dataclass
class ExtractedRelation:
    source_slug: str
    source_type: str
    target_slug: str
    target_type: str
    relation_type: str
    weight: float = 1.0
    confidence: float = 1.0
    evidence_chunk_ids: List[str] = field(default_factory=list)

    def __post_init__(self):
        if hasattr(self.relation_type, 'value'):
            self.relation_type = self.relation_type.value
        if hasattr(self.source_type, 'value'):
            self.source_type = self.source_type.value
        if hasattr(self.target_type, 'value'):
            self.target_type = self.target_type.value
