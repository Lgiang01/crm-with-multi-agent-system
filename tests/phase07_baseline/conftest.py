"""
tests/phase07_baseline/conftest.py

Pytest configuration and reusable fixtures for Phase 07 baseline characterisation tests.
Provides fixtures and factory helpers for test users, groups, departments, sample paragraph,
sample product, sample knowledge index run, active pointer, and sidecar reasoning graph.
"""

import os
import uuid
import django
import pytest
from langgraph.checkpoint.memory import MemorySaver

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "webcrm.settings")
django.setup()

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.test import Client
from common.models import Department
from crm.models import Currency
from crm.models.product import Product, ProductCategory
from help.models import Page, Paragraph
from agent_runtime.models import (
    IndexRunStatus,
    IndexSlot,
    KnowledgeActivePointer,
    KnowledgeIndexRun,
)
from sidecar.graph.builder import build_reasoning_graph
from sidecar.providers.mock import MockLLMProvider

User = get_user_model()


def create_baseline_groups():
    """Creates standard CRM, Governance, and Tasks groups."""
    groups = {
        'coworkers': Group.objects.get_or_create(name='co-workers')[0],
        'chiefs': Group.objects.get_or_create(name='chiefs')[0],
        'managers': Group.objects.get_or_create(name='managers')[0],
        'operators': Group.objects.get_or_create(name='operators')[0],
        'superoperators': Group.objects.get_or_create(name='superoperators')[0],
        'task_operators': Group.objects.get_or_create(name='task_operators')[0],
        'department_heads': Group.objects.get_or_create(name='department heads')[0],
        'accountants': Group.objects.get_or_create(name='accountants')[0],
    }
    return groups


def create_baseline_departments():
    """Creates isolated departments for Phase 07 baseline tests."""
    dept_sales = Department.objects.create(name=f"Sales Dept P07 {uuid.uuid4().hex[:6]}")
    dept_support = Department.objects.create(name=f"Support Dept P07 {uuid.uuid4().hex[:6]}")
    return {
        'sales': dept_sales,
        'support': dept_support,
    }


def create_baseline_users(groups=None, departments=None):
    """Creates standard users across roles."""
    if groups is None:
        groups = create_baseline_groups()
    if departments is None:
        departments = create_baseline_departments()

    admin = User.objects.create_superuser(
        username=f"p07_admin_{uuid.uuid4().hex[:6]}",
        password="password123",
        email="admin_p07@example.com",
    )
    admin.groups.add(groups['coworkers'])

    superoperator = User.objects.create_user(
        username=f"p07_superop_{uuid.uuid4().hex[:6]}",
        password="password123",
        email="superop_p07@example.com",
    )
    superoperator.groups.add(groups['coworkers'], groups['superoperators'], departments['sales'])

    chief = User.objects.create_user(
        username=f"p07_chief_{uuid.uuid4().hex[:6]}",
        password="password123",
        email="chief_p07@example.com",
    )
    chief.groups.add(groups['coworkers'], groups['chiefs'], departments['sales'])
    chief.is_chief = True
    chief.save()

    operator = User.objects.create_user(
        username=f"p07_op_{uuid.uuid4().hex[:6]}",
        password="password123",
        email="op_p07@example.com",
    )
    operator.groups.add(groups['coworkers'], groups['operators'], departments['sales'])
    operator.is_operator = True
    operator.save()

    return {
        'admin': admin,
        'superoperator': superoperator,
        'chief': chief,
        'operator': operator,
    }


def create_sample_paragraph(groups=None):
    """Creates a sample help.Page and help.Paragraph."""
    page = Page.objects.create(
        app_label="crm",
        model="product",
        page="l",
        title="CRM Product Knowledge Page",
        language_code="en",
    )
    paragraph = Paragraph.objects.create(
        document=page,
        title="Product Setup and Knowledge Guide",
        content="Detailed instructions on how CRM products are mapped and queried.",
        language_code="en",
        draft=True,
        verification_required=True,
        index_number=1,
    )
    if groups:
        for g in groups:
            paragraph.groups.add(g)
    return page, paragraph


def create_sample_product(department=None):
    """Creates a sample crm.Product with category, currency, and department."""
    usd, _ = Currency.objects.get_or_create(
        name="USD",
        defaults={
            "rate_to_state_currency": 1,
            "rate_to_marketing_currency": 1,
            "is_state_currency": True,
        }
    )
    category, _ = ProductCategory.objects.get_or_create(
        name=f"Enterprise Software {uuid.uuid4().hex[:6]}",
        defaults={"description": "Software products"}
    )
    product = Product.objects.create(
        name="GraphRAG License Pro",
        description="Enterprise Knowledge Graph RAG retrieval platform license.",
        price=4999.00,
        currency=usd,
        product_category=category,
        department=department,
        on_sale=True,
        type="S",
    )
    return product


def create_sample_index_run_and_pointer(scope="global", slot=IndexSlot.BLUE):
    """Creates a sample KnowledgeIndexRun and KnowledgeActivePointer."""
    run = KnowledgeIndexRun.objects.create(
        slot=slot,
        model_name="text-embedding-004",
        dimensions=768,
        status=IndexRunStatus.BUILDING,
        manifest={"sources": ["help.Paragraph", "crm.Product"], "version": 1},
        validation_evidence={"benchmark": "accuracy_98pct", "eval_samples": 50},
    )
    pointer = KnowledgeActivePointer.objects.create(
        scope=scope,
        active_run=run,
        version_token=uuid.uuid4().hex,
        version=1,
    )
    return run, pointer


# ---------------------------------------------------------------------------
# Pytest Fixtures
# ---------------------------------------------------------------------------

@pytest.fixture
def standard_groups():
    return create_baseline_groups()


@pytest.fixture
def baseline_departments():
    return create_baseline_departments()


@pytest.fixture
def baseline_users(standard_groups, baseline_departments):
    return create_baseline_users(groups=standard_groups, departments=baseline_departments)


@pytest.fixture
def sample_paragraph(standard_groups):
    return create_sample_paragraph(groups=[standard_groups['coworkers']])


@pytest.fixture
def sample_product(baseline_departments):
    return create_sample_product(department=baseline_departments['sales'])


@pytest.fixture
def sample_index_run():
    run, _ = create_sample_index_run_and_pointer()
    return run


@pytest.fixture
def sample_active_pointer():
    _, pointer = create_sample_index_run_and_pointer()
    return pointer


@pytest.fixture
def memory_checkpointer():
    return MemorySaver()


@pytest.fixture
def mock_provider():
    return MockLLMProvider(default_text="Phase 07 baseline mock response.", simulated_tokens=75)


@pytest.fixture
def reasoning_graph(mock_provider, memory_checkpointer):
    return build_reasoning_graph(provider=mock_provider, checkpointer=memory_checkpointer)


@pytest.fixture
def client():
    return Client()
