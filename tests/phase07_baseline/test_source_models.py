"""
tests/phase07_baseline/test_source_models.py

Phase 07 Baseline Characterisation Suite: Source Models State.
Captures verbatim Phase 06 baseline behavior for knowledge ingestion sources:
1. help.Paragraph:
   - Fields: draft (default True), verification_required (default True), language_code, groups (M2M to auth.Group).
   - INVARIANT: Confirms Paragraph has NO timestamp fields (no created_at, updated_at, creation_date, update_date).
2. crm.Product:
   - Fields: department (FK auth.Group via Base1), on_sale (default True), update_date, creation_date, price, currency.
"""

from decimal import Decimal
from django.contrib.auth.models import Group
from django.test import TestCase
from django.utils import timezone

from crm.models import Currency
from crm.models.product import Product, ProductCategory
from help.models import Page, Paragraph
from tests.phase07_baseline.conftest import (
    create_baseline_departments,
    create_baseline_groups,
    create_sample_paragraph,
    create_sample_product,
)


class TestPhase07SourceModelsBaseline(TestCase):
    """
    Verifies baseline fields, defaults, constraints, and timestamp characteristics
    for help.Paragraph and crm.Product models prior to Phase 07 GraphRAG-lite indexing.
    """

    def setUp(self):
        self.groups = create_baseline_groups()
        self.departments = create_baseline_departments()

    def test_paragraph_fields_and_defaults(self):
        """
        Verify help.Paragraph schema:
        - document (FK to Page)
        - groups (M2M to auth.Group, blank=True)
        - title (CharField, max_length=250, null=True, blank=True)
        - content (TextField, blank=True, default='')
        - language_code (CharField, max_length=7, choices)
        - draft (BooleanField, default=True)
        - verification_required (BooleanField, default=True)
        - index_number (SmallIntegerField, default=1)
        - link1 (ForeignKey to self, null=True, blank=True)
        """
        paragraph_fields = {f.name: f for f in Paragraph._meta.get_fields()}

        # Verify field existence
        self.assertIn('document', paragraph_fields)
        self.assertIn('groups', paragraph_fields)
        self.assertIn('title', paragraph_fields)
        self.assertIn('content', paragraph_fields)
        self.assertIn('language_code', paragraph_fields)
        self.assertIn('draft', paragraph_fields)
        self.assertIn('verification_required', paragraph_fields)
        self.assertIn('index_number', paragraph_fields)
        self.assertIn('link1', paragraph_fields)

        # Verify defaults upon instantiation
        page, paragraph = create_sample_paragraph()
        self.assertTrue(paragraph.draft)
        self.assertTrue(paragraph.verification_required)
        self.assertEqual(paragraph.index_number, 1)
        self.assertEqual(paragraph.language_code, "en")
        self.assertEqual(paragraph.document_id, page.id)

    def test_paragraph_has_no_timestamp_fields(self):
        """
        CRITICAL INVARIANT FOR PHASERAG-07:
        help.Paragraph does NOT have any timestamp fields (created_at, updated_at, creation_date, update_date).
        This characterisation test asserts the absence of timestamps so Phase 07 knowledge indexers
        must account for content hash or revision tracking instead of relying on model timestamps.
        """
        all_field_names = {f.name for f in Paragraph._meta.get_fields()}

        forbidden_timestamp_fields = {
            'created_at',
            'updated_at',
            'creation_date',
            'update_date',
            'created',
            'modified',
            'timestamp',
            'modified_at',
        }

        # Assert no timestamp fields exist on help.Paragraph
        detected_timestamps = forbidden_timestamp_fields.intersection(all_field_names)
        self.assertEqual(
            len(detected_timestamps),
            0,
            f"help.Paragraph must not have timestamp fields in Phase 06 baseline, found: {detected_timestamps}",
        )

        # Confirm Paragraph does not inherit from common.models.Base
        from common.models import Base
        self.assertFalse(
            issubclass(Paragraph, Base),
            "help.Paragraph should NOT inherit from common.models.Base",
        )

    def test_paragraph_m2m_groups_relationship(self):
        """
        Verify help.Paragraph.groups is a ManyToManyField to auth.Group.
        If no group is assigned, paragraph is restricted to superuser only.
        """
        page, paragraph = create_sample_paragraph()
        self.assertEqual(paragraph.groups.count(), 0)

        # Associate multiple groups
        group_coworkers = self.groups['coworkers']
        group_operators = self.groups['operators']
        paragraph.groups.add(group_coworkers, group_operators)

        self.assertEqual(paragraph.groups.count(), 2)
        group_names = set(paragraph.groups.values_list('name', flat=True))
        self.assertEqual(group_names, {'co-workers', 'operators'})

        # Verify reverse relation
        self.assertIn(paragraph, group_coworkers.paragraph_set.all())

    def test_product_fields_and_defaults(self):
        """
        Verify crm.Product schema:
        - department (ForeignKey to auth.Group from Base1)
        - on_sale (BooleanField, default=True)
        - update_date (DateTimeField, auto_now=True from Base)
        - creation_date (DateTimeField, default=timezone.now from Base)
        - price (DecimalField, max_digits=10, decimal_places=2, blank=True, null=True)
        - currency (ForeignKey to crm.Currency, blank=True, null=True)
        - product_category (ForeignKey to crm.ProductCategory)
        - owner is None (explicitly shadowed)
        """
        product_fields = {f.name: f for f in Product._meta.get_fields()}

        # Verify field existence
        self.assertIn('department', product_fields)
        self.assertIn('on_sale', product_fields)
        self.assertIn('update_date', product_fields)
        self.assertIn('creation_date', product_fields)
        self.assertIn('price', product_fields)
        self.assertIn('currency', product_fields)
        self.assertIn('product_category', product_fields)
        self.assertIn('name', product_fields)
        self.assertIn('description', product_fields)
        self.assertIn('type', product_fields)

        # Verify owner is None
        self.assertIsNone(Product.owner)

        # Create instance and verify values
        sales_dept_group = self.departments['sales']
        product = create_sample_product(department=sales_dept_group)

        self.assertTrue(product.on_sale)
        self.assertEqual(product.price, Decimal("4999.00"))
        self.assertEqual(product.currency.name, "USD")
        self.assertEqual(product.department_id, sales_dept_group.id)
        self.assertIsNotNone(product.creation_date)
        self.assertIsNotNone(product.update_date)

        # Check update_date modifies on save
        prev_update_date = product.update_date
        product.price = Decimal("5499.00")
        product.save(update_fields=['price', 'update_date'])
        product.refresh_from_db()

        self.assertGreaterEqual(product.update_date, prev_update_date)
        self.assertEqual(product.price, Decimal("5499.00"))

    def test_product_inheritance_from_base1_and_base(self):
        """
        Verify crm.Product inherits from common.models.Base1 (which inherits from Base),
        ensuring department FK to auth.Group with related_name 'crm_product_department_related'.
        """
        from common.models import Base, Base1
        self.assertTrue(issubclass(Product, Base1))
        self.assertTrue(issubclass(Product, Base))

        dept_field = Product._meta.get_field('department')
        self.assertEqual(dept_field.related_model, Group)
        self.assertEqual(dept_field.remote_field.related_name, "crm_product_department_related")
