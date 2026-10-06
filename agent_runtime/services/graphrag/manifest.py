import hashlib
from typing import Any, Dict, List, Optional, Tuple
from django.utils import timezone

GLOBAL_DENYLIST = [
    'crm.deal',
    'crm.payment',
    'crm.contact',
    'crm.lead',
    'crm.crmemail',
    'chat.chatmessage',
    'voip',
    'audit',
]

WHITELIST = [
    'help.paragraph',
    'crm.product',
]


class DenylistedSourceError(PermissionError, ValueError):
    """Raised when an ingested source model is on the global denylist."""
    pass


class UnauthorizedSourceError(PermissionError, ValueError):
    """Raised when an ingested source model is not on the whitelist."""
    pass


class SourceManifestAdapter:
    """
    Adapter responsible for:
    1. Validating source models against strict Whitelist and Global Denylist.
    2. Extracting approved grounding content from help.Paragraph and crm.Product.
    3. Calculating deterministic SHA-256 canonical content revisions.
    4. Mapping access control lists (allowed_groups and is_public).
    5. Generating comprehensive source manifest dictionaries.
    """

    WHITELIST = WHITELIST
    GLOBAL_DENYLIST = GLOBAL_DENYLIST

    @classmethod
    def validate_source(cls, source_name: str) -> None:
        """
        Validates a source model name against the global denylist and whitelist.
        Throws DenylistedSourceError or UnauthorizedSourceError if invalid.
        """
        normalized = (source_name or "").strip().lower()
        for denied in cls.GLOBAL_DENYLIST:
            if normalized == denied or normalized.startswith(f"{denied}.") or f".{denied}" in normalized:
                raise DenylistedSourceError(
                    f"Model '{source_name}' is forbidden by the global GraphRAG denylist."
                )
        if normalized not in cls.WHITELIST:
            raise UnauthorizedSourceError(
                f"Model '{source_name}' is not in the GraphRAG whitelist ({cls.WHITELIST})."
            )

    @classmethod
    def calculate_paragraph_hash(cls, paragraph) -> str:
        """
        Calculates SHA-256 canonical content hash for help.Paragraph:
        f"{p.id}:{p.title}:{p.content}:{p.language_code}:{p.document_id}:{','.join(sorted(str(g.id) for g in p.groups.all()))}"
        """
        p_id = paragraph.id
        title_val = "" if paragraph.title is None else str(paragraph.title)
        content_val = "" if paragraph.content is None else str(paragraph.content)
        lang_val = "" if paragraph.language_code is None else str(paragraph.language_code)
        doc_id_val = "" if paragraph.document_id is None else str(paragraph.document_id)
        
        group_ids = sorted(str(g.id) for g in paragraph.groups.all())
        groups_str = ",".join(group_ids)

        canonical_repr = f"{p_id}:{title_val}:{content_val}:{lang_val}:{doc_id_val}:{groups_str}"
        return hashlib.sha256(canonical_repr.encode('utf-8')).hexdigest()

    @classmethod
    def calculate_product_hash(cls, product) -> str:
        """
        Calculates SHA-256 canonical content hash for crm.Product:
        f"{prod.id}:{prod.name}:{prod.description}:{prod.department_id}:{prod.price}:{prod.currency}"
        """
        prod_id = product.id
        name_val = "" if product.name is None else str(product.name)
        desc_val = "" if product.description is None else str(product.description)
        dept_val = "" if product.department_id is None else str(product.department_id)
        price_val = "" if product.price is None else str(product.price)
        curr_val = "" if product.currency is None else str(product.currency)

        canonical_repr = f"{prod_id}:{name_val}:{desc_val}:{dept_val}:{price_val}:{curr_val}"
        return hashlib.sha256(canonical_repr.encode('utf-8')).hexdigest()

    def extract_paragraphs(self, queryset=None) -> List[Dict[str, Any]]:
        """
        Extracts verified, non-draft paragraphs from help.Paragraph.
        """
        self.validate_source('help.paragraph')
        from help.models import Paragraph

        if queryset is None:
            queryset = Paragraph.objects.filter(
                draft=False,
                verification_required=False
            ).prefetch_related('groups').select_related('document')

        items = []
        for p in queryset:
            # Re-verify filters in case an explicit custom queryset was passed
            if p.draft or p.verification_required:
                continue

            content_hash = self.calculate_paragraph_hash(p)
            allowed_groups = [g.id for g in p.groups.all()]
            is_public = (len(allowed_groups) == 0)

            # Compose text content for chunking
            title_part = f"{p.title}\n" if p.title else ""
            text_content = f"{title_part}{p.content or ''}".strip()

            items.append({
                'source_model': 'help.paragraph',
                'source_id': str(p.id),
                'source_revision': content_hash,
                'text_content': text_content,
                'allowed_groups': allowed_groups,
                'is_public': is_public,
                'metadata': {
                    'title': p.title or '',
                    'document_id': p.document_id,
                    'language_code': p.language_code or '',
                }
            })
        return items

    def extract_products(self, queryset=None) -> List[Dict[str, Any]]:
        """
        Extracts active on-sale products from crm.Product.
        """
        self.validate_source('crm.product')
        from crm.models import Product

        if queryset is None:
            queryset = Product.objects.filter(on_sale=True).select_related('department', 'currency')

        items = []
        for prod in queryset:
            if not prod.on_sale:
                continue

            content_hash = self.calculate_product_hash(prod)
            allowed_groups = [prod.department_id] if prod.department_id else []
            is_public = (len(allowed_groups) == 0)

            desc_part = f"\n{prod.description}" if prod.description else ""
            text_content = f"{prod.name}{desc_part}".strip()

            items.append({
                'source_model': 'crm.product',
                'source_id': str(prod.id),
                'source_revision': content_hash,
                'text_content': text_content,
                'allowed_groups': allowed_groups,
                'is_public': is_public,
                'metadata': {
                    'name': prod.name,
                    'price': str(prod.price) if prod.price is not None else None,
                    'department_id': prod.department_id,
                }
            })
        return items

    def extract_all(self) -> Tuple[List[Dict[str, Any]], Dict[str, Any]]:
        """
        Extracts all eligible knowledge items from both help.paragraph and crm.product,
        returning the items and the summary manifest dictionary.
        """
        paragraph_items = self.extract_paragraphs()
        product_items = self.extract_products()

        all_items = paragraph_items + product_items
        manifest = self.build_manifest(paragraph_items, product_items)
        return all_items, manifest

    def build_manifest(
        self,
        paragraph_items: List[Dict[str, Any]],
        product_items: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """
        Builds a manifest dictionary summarizing source counts and revisions.
        """
        return {
            'manifest_version': '1.0.0',
            'generated_at': timezone.now().isoformat(),
            'sources': {
                'help.paragraph': {
                    'count': len(paragraph_items),
                    'revisions': [item['source_revision'] for item in paragraph_items],
                },
                'crm.product': {
                    'count': len(product_items),
                    'revisions': [item['source_revision'] for item in product_items],
                },
            },
            'total_items': len(paragraph_items) + len(product_items),
        }
