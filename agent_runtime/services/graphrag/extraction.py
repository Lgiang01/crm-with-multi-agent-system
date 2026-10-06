import re
from typing import Any, Dict, List, Optional, Set, Tuple
from django.db import transaction

from agent_runtime.models.enums import GraphEntityType, GraphRelationType
from agent_runtime.models.graphrag import GraphRAGChunk, GraphRAGEntity, GraphRAGRelation
from .ontology import ExtractedEntity, ExtractedRelation, generate_canonical_slug


class OntologyExtractor:
    """
    Extracts structured domain entities and relations from text chunks.
    Ensures 100% of relations are backed by supporting evidence chunks (No dangling relations).
    """

    # Keyword patterns for Entity classification
    POLICY_KEYWORDS = [
        r'\bchính\s+sách\b', r'\bquy\s+chế\b', r'\bđiều\s+khoản\b',
        r'\bchiết\s+khấu\b', r'\bpolicy\b', r'\bdiscount\b', r'\bbảo\s+mật\b'
    ]
    SLA_KEYWORDS = [
        r'\bsla\b', r'\bcam\s+kết\b', r'\bthời\s+gian\s+phản\s+hồi\b',
        r'\buptime\b', r'\bkhắc\s+phục\s+sự\s+cố\b', r'\b24/7\b', r'\bgold\s+sla\b'
    ]
    REQ_KEYWORDS = [
        r'\byêu\s+cầu\b', r'\btối\s+thiểu\b', r'\bhạ\s+tầng\b',
        r'\brequirement\b', r'\bprerequisite\b', r'\bcấu\s+hình\b', r'\buser\s+seats\b'
    ]
    FEATURE_KEYWORDS = [
        r'\btính\s+năng\b', r'\bchức\s+năng\b', r'\bfeature\b',
        r'\bmodule\b', r'\btích\s+hợp\b', r'\bapi\b', r'\brbac\b', r'\bwebhook\b'
    ]
    PRODUCT_KEYWORDS = [
        r'\bsản\s+phẩm\b', r'\bgói\b', r'\bproduct\b',
        r'\bcloudcrm\b', r'\bon-premise\b', r'\bconnector\b', r'\benterprise\b'
    ]

    # Keyword patterns for Relation classification
    SUPERSEDES_PATTERNS = [
        r'thay\s+thế\s+(?:cho\s+)?([^\.,;\n]+)',
        r'bãi\s+bỏ\s+([^\.,;\n]+)',
        r'supersedes\s+([^\.,;\n]+)',
        r'áp\s+dụng\s+thay\s+([^\.,;\n]+)',
    ]
    REQUIRES_PATTERNS = [
        r'yêu\s+cầu\s+([^\.,;\n]+)',
        r'cần\s+có\s+([^\.,;\n]+)',
        r'requires\s+([^\.,;\n]+)',
        r'bắt\s+buộc\s+([^\.,;\n]+)',
    ]
    COMPATIBLE_PATTERNS = [
        r'tương\s+thích\s+(?:với\s+)?([^\.,;\n]+)',
        r'compatible\s+with\s+([^\.,;\n]+)',
        r'kết\s+hợp\s+với\s+([^\.,;\n]+)',
        r'hoạt\s+động\s+cùng\s+([^\.,;\n]+)',
    ]
    PART_OF_PATTERNS = [
        r'là\s+bộ\s+phận\s+của\s+([^\.,;\n]+)',
        r'part\s+of\s+([^\.,;\n]+)',
        r'thuộc\s+(?:gói\s+)?([^\.,;\n]+)',
    ]

    def _matches_any(self, text: str, patterns: List[str]) -> bool:
        lower = text.lower()
        return any(re.search(pat, lower) for pat in patterns)

    def extract_entities_from_text(
        self,
        text: str,
        source_model: str = '',
        metadata: Optional[Dict[str, Any]] = None
    ) -> List[ExtractedEntity]:
        """
        Heuristic extraction of domain entities based on lexical markers and document metadata.
        """
        entities: List[ExtractedEntity] = []
        seen_keys: Set[Tuple[str, str]] = set()

        def add_entity(name: str, etype: str, desc: str = ''):
            clean_name = name.strip(' -:.,;()[]"\'')
            if len(clean_name) < 2:
                return
            slug = generate_canonical_slug(clean_name)
            key = (slug, etype)
            if key not in seen_keys:
                seen_keys.add(key)
                entities.append(ExtractedEntity(
                    name=clean_name,
                    entity_type=etype,
                    canonical_slug=slug,
                    description=desc
                ))

        # 1. Product metadata integration
        if source_model == 'crm.product' and metadata and metadata.get('name'):
            add_entity(metadata['name'], GraphEntityType.PRODUCT, "Product catalog item")

        # 2. Paragraph title integration
        if source_model == 'help.paragraph' and metadata and metadata.get('title'):
            title = metadata['title']
            if self._matches_any(title, self.POLICY_KEYWORDS):
                add_entity(title, GraphEntityType.POLICY, "Knowledge policy document")
            if self._matches_any(title, self.SLA_KEYWORDS):
                add_entity(title, GraphEntityType.SLA, "Service level agreement")
            if self._matches_any(title, self.REQ_KEYWORDS):
                add_entity(title, GraphEntityType.REQUIREMENT, "System requirement specification")
            if self._matches_any(title, self.PRODUCT_KEYWORDS):
                add_entity(title, GraphEntityType.PRODUCT, "Product documentation")
            if self._matches_any(title, self.FEATURE_KEYWORDS):
                add_entity(title, GraphEntityType.FEATURE, "Product feature guide")

        # 3. Text content line-by-line scanning
        lines = [line.strip() for line in text.split('\n') if line.strip()]
        for line in lines:
            # Bullet point or heading features
            if line.startswith(('-', '*', '•', '1.', '2.', '3.')):
                clean_bullet = line.lstrip('-*•0123456789. ').strip()
                if self._matches_any(clean_bullet, self.PRODUCT_KEYWORDS):
                    add_entity(clean_bullet[:60], GraphEntityType.PRODUCT, clean_bullet)
                elif self._matches_any(clean_bullet, self.POLICY_KEYWORDS):
                    add_entity(clean_bullet[:60], GraphEntityType.POLICY, clean_bullet)
                elif self._matches_any(clean_bullet, self.SLA_KEYWORDS):
                    add_entity(clean_bullet[:60], GraphEntityType.SLA, clean_bullet)
                elif self._matches_any(clean_bullet, self.REQ_KEYWORDS):
                    add_entity(clean_bullet[:60], GraphEntityType.REQUIREMENT, clean_bullet)
                elif self._matches_any(clean_bullet, self.FEATURE_KEYWORDS) or len(clean_bullet.split()) <= 8:
                    add_entity(clean_bullet[:60], GraphEntityType.FEATURE, clean_bullet)
            else:
                # Named entities by explicit keyword presence
                clean_line = line.strip()
                # Split multiple entities if comma / period separated
                if self._matches_any(clean_line, self.PRODUCT_KEYWORDS):
                    # Check if line mentions multiple products or single product
                    for m in re.finditer(r'(?:sản phẩm\s+|gói\s+)?([A-Za-z0-9_\-\s]+(?:CRM|Pro|Connector|Enterprise|Starter)[A-Za-z0-9_\-]*)', clean_line, re.IGNORECASE):
                        pname = m.group(0).strip()
                        if len(pname) >= 3:
                            add_entity(pname, GraphEntityType.PRODUCT, clean_line)
                    if not any(e.entity_type == GraphEntityType.PRODUCT for e in entities):
                        add_entity(clean_line[:60], GraphEntityType.PRODUCT, clean_line)

                if self._matches_any(clean_line, self.POLICY_KEYWORDS) and len(clean_line) < 150:
                    # Check if line indicates supersession between two policies
                    m_super = re.search(r'^(.*?)\s+(?:thay\s+thế\s+(?:cho\s+)?|supersedes\s+|bãi\s+bỏ\s+)(.*)$', clean_line, re.IGNORECASE)
                    if m_super:
                        pol_new = m_super.group(1).strip(' -:.,;')
                        pol_old = m_super.group(2).strip(' -:.,;')
                        if pol_new and pol_old:
                            add_entity(pol_new, GraphEntityType.POLICY, clean_line)
                            add_entity(pol_old, GraphEntityType.POLICY, clean_line)
                    else:
                        add_entity(clean_line[:60], GraphEntityType.POLICY, clean_line)
                if self._matches_any(clean_line, self.SLA_KEYWORDS) and len(clean_line) < 100:
                    add_entity(clean_line[:60], GraphEntityType.SLA, clean_line)
                if self._matches_any(clean_line, self.REQ_KEYWORDS) and len(clean_line) < 100:
                    add_entity(clean_line[:60], GraphEntityType.REQUIREMENT, clean_line)
                if self._matches_any(clean_line, self.FEATURE_KEYWORDS) and len(clean_line) < 100:
                    add_entity(clean_line[:60], GraphEntityType.FEATURE, clean_line)

        return entities

    def extract_relations_from_text(
        self,
        text: str,
        entities: List[ExtractedEntity],
        chunk_id: Optional[str] = None
    ) -> List[ExtractedRelation]:
        """
        Infers relations between co-occurring entities within the same chunk text.
        Every returned relation is bound to chunk_id (if provided).
        """
        relations: List[ExtractedRelation] = []
        if len(entities) < 2:
            return relations

        evidence_ids = [str(chunk_id)] if chunk_id else []
        seen_relations = set()

        def add_rel(source: ExtractedEntity, target: ExtractedEntity, rel_type: str, weight: float = 1.0):
            if source.canonical_slug == target.canonical_slug and source.entity_type == target.entity_type:
                return
            key = (source.canonical_slug, target.canonical_slug, rel_type)
            if key not in seen_relations:
                seen_relations.add(key)
                relations.append(ExtractedRelation(
                    source_slug=source.canonical_slug,
                    source_type=source.entity_type,
                    target_slug=target.canonical_slug,
                    target_type=target.entity_type,
                    relation_type=rel_type,
                    weight=weight,
                    confidence=1.0,
                    evidence_chunk_ids=list(evidence_ids)
                ))

        lower_text = text.lower()

        # Categorize entities by type for directed linking
        products = [e for e in entities if e.entity_type == GraphEntityType.PRODUCT]
        features = [e for e in entities if e.entity_type == GraphEntityType.FEATURE]
        policies = [e for e in entities if e.entity_type == GraphEntityType.POLICY]
        slas = [e for e in entities if e.entity_type == GraphEntityType.SLA]
        requirements = [e for e in entities if e.entity_type == GraphEntityType.REQUIREMENT]

        # 1. FEATURE -> PART_OF -> PRODUCT
        for f in features:
            for p in products:
                add_rel(f, p, GraphRelationType.PART_OF, weight=1.0)

        # 2. PRODUCT / FEATURE -> REQUIRES -> REQUIREMENT
        for req in requirements:
            for p in products:
                add_rel(p, req, GraphRelationType.REQUIRES, weight=1.0)
            if not products:
                for f in features:
                    add_rel(f, req, GraphRelationType.REQUIRES, weight=0.8)

        # 3. PRODUCT / FEATURE -> GOVERNED_BY -> POLICY
        for pol in policies:
            for p in products:
                add_rel(p, pol, GraphRelationType.GOVERNED_BY, weight=1.0)
            if not products:
                for f in features:
                    add_rel(f, pol, GraphRelationType.GOVERNED_BY, weight=0.8)

        # 4. PRODUCT -> GOVERNED_BY -> SLA
        for sla in slas:
            for p in products:
                add_rel(p, sla, GraphRelationType.GOVERNED_BY, weight=1.0)

        # 5. POLICY (New) -> SUPERSEDES -> POLICY (Old)
        if len(policies) >= 2:
            # Check for supersession language or multiple policies
            has_supersedes = any(re.search(pat, lower_text) for pat in self.SUPERSEDES_PATTERNS)
            if has_supersedes or len(policies) >= 2:
                add_rel(policies[0], policies[1], GraphRelationType.SUPERSEDES, weight=1.0)

        # 6. PRODUCT -> COMPATIBLE_WITH -> PRODUCT
        if len(products) >= 2:
            has_compatible = any(re.search(pat, lower_text) for pat in self.COMPATIBLE_PATTERNS)
            if has_compatible or len(products) >= 2:
                add_rel(products[0], products[1], GraphRelationType.COMPATIBLE_WITH, weight=1.0)
                add_rel(products[1], products[0], GraphRelationType.COMPATIBLE_WITH, weight=1.0)

        return relations

    def extract_from_chunk(self, chunk: GraphRAGChunk) -> Tuple[List[ExtractedEntity], List[ExtractedRelation]]:
        """
        Extracts both entities and relations for a single persisted GraphRAGChunk.
        """
        text = chunk.text_content
        metadata = {'source_model': chunk.source_model, 'source_id': chunk.source_id}
        entities = self.extract_entities_from_text(text, source_model=chunk.source_model, metadata=metadata)
        relations = self.extract_relations_from_text(text, entities, chunk_id=str(chunk.id))
        return entities, relations

    def extract_and_persist(
        self,
        index_run,
        chunks: List[GraphRAGChunk]
    ) -> Tuple[List[GraphRAGEntity], List[GraphRAGRelation]]:
        """
        End-to-end extraction from a list of chunks, persisting entities and relations.
        GUARANTEE: Every persisted relation is strictly bound to evidence_chunks.
        """
        entities_dict: Dict[Tuple[str, str], GraphRAGEntity] = {}
        persisted_relations: List[GraphRAGRelation] = []

        with transaction.atomic():
            # 1. Extract and upsert entities across all chunks
            for chunk in chunks:
                extracted_entities = self.extract_entities_from_text(
                    chunk.text_content,
                    source_model=chunk.source_model
                )
                for ee in extracted_entities:
                    key = (ee.canonical_slug, ee.entity_type)
                    if key not in entities_dict:
                        entity_obj, _ = GraphRAGEntity.objects.get_or_create(
                            index_run=index_run,
                            canonical_slug=ee.canonical_slug,
                            entity_type=ee.entity_type,
                            defaults={
                                'name': ee.name,
                                'description': ee.description,
                            }
                        )
                        entities_dict[key] = entity_obj

            # 2. Extract and upsert relations with evidence binding
            for chunk in chunks:
                chunk_entities = self.extract_entities_from_text(
                    chunk.text_content,
                    source_model=chunk.source_model
                )
                chunk_relations = self.extract_relations_from_text(
                    chunk.text_content,
                    chunk_entities,
                    chunk_id=str(chunk.id)
                )

                for er in chunk_relations:
                    src_entity = entities_dict.get((er.source_slug, er.source_type))
                    tgt_entity = entities_dict.get((er.target_slug, er.target_type))

                    if not src_entity or not tgt_entity:
                        continue

                    relation_obj, _ = GraphRAGRelation.objects.get_or_create(
                        index_run=index_run,
                        source_entity=src_entity,
                        target_entity=tgt_entity,
                        relation_type=er.relation_type,
                        defaults={
                            'weight': er.weight,
                            'confidence': er.confidence,
                        }
                    )
                    # Bind evidence chunk - MUST NEVER BE EMPTY
                    relation_obj.evidence_chunks.add(chunk)
                    persisted_relations.append(relation_obj)

        return list(entities_dict.values()), persisted_relations
