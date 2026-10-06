"""
Pytest configuration and baseline fixtures for Phase 09 Characterisation Suite.
Captures baseline state of Phase 08 prior to Phase 09 Cited Sales Guidance changes.
"""

import os
import django
import pytest
from langgraph.checkpoint.memory import MemorySaver

# Ensure Django settings are configured for both direct pytest and manage.py test runs
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "webcrm.settings")
django.setup()

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from common.models import Department
from crm.models import Company, Contact, Deal, Stage
from sidecar.providers.mock import MockLLMProvider
from sidecar.graph.builder import build_reasoning_graph

User = get_user_model()


@pytest.fixture
def mock_provider():
    """Deterministic Mock LLM provider for Sidecar reasoning tests."""
    return MockLLMProvider(default_text="Phase 08 baseline mock reasoning output.", simulated_tokens=75)


@pytest.fixture
def memory_checkpointer():
    """In-memory checkpointer for StateGraph execution."""
    return MemorySaver()


@pytest.fixture
def reasoning_graph(mock_provider, memory_checkpointer):
    """Pre-compiled StateGraph with mock provider."""
    return build_reasoning_graph(provider=mock_provider, checkpointer=memory_checkpointer)


@pytest.fixture
def baseline_department(db):
    """Standard Sales Department for Phase 09 baseline fixtures."""
    Group.objects.get_or_create(name="co-workers")
    dept, _ = Department.objects.get_or_create(name="Sales Dept Baseline P09")
    return dept


@pytest.fixture
def baseline_sales_user(db, baseline_department):
    """Standard sales user for role and permissions verification."""
    coworkers_group, _ = Group.objects.get_or_create(name="co-workers")
    user, _ = User.objects.get_or_create(
        username="sales_baseline_p09",
        defaults={
            "email": "sales_p09@crm.local",
            "is_staff": True,
        },
    )
    user.groups.add(coworkers_group)
    user.groups.add(baseline_department)
    return user


@pytest.fixture
def baseline_company(db, baseline_sales_user, baseline_department):
    """Standard company fixture for deal testing."""
    company, _ = Company.objects.get_or_create(
        full_name="Acme Enterprise P09",
        defaults={
            "owner": baseline_sales_user,
            "department": baseline_department,
            "phone": "+1-555-0909",
        },
    )
    return company


@pytest.fixture
def baseline_contact(db, baseline_sales_user, baseline_department, baseline_company):
    """Standard contact fixture."""
    contact, _ = Contact.objects.get_or_create(
        email="contact_p09@acme.com",
        defaults={
            "first_name": "Alice",
            "last_name": "Sales",
            "phone": "+1-555-0911",
            "owner": baseline_sales_user,
            "department": baseline_department,
            "company": baseline_company,
        },
    )
    return contact


@pytest.fixture
def baseline_deal(db, baseline_sales_user, baseline_department, baseline_company, baseline_contact):
    """Standard Deal fixture for sales guidance baseline testing."""
    stage, _ = Stage.objects.get_or_create(name="Discovery P09", defaults={"order": 1})
    deal, _ = Deal.objects.get_or_create(
        name="Enterprise Cloud Migration P09",
        defaults={
            "owner": baseline_sales_user,
            "department": baseline_department,
            "company": baseline_company,
            "contact": baseline_contact,
            "stage": stage,
            "amount": 150000.0,
        },
    )
    return deal
