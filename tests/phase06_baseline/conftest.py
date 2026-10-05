"""
Pytest configuration and fixtures for Phase 06 baseline characterisation tests.
Captures baseline state of Phase 05 CRM Scoping, Dashboard Resolver, Control Plane, Sidecar, and UI templates
BEFORE Phase 06 Workspace & BFF changes are introduced.
"""

import os
import django
import pytest
from langgraph.checkpoint.memory import MemorySaver

# Default to PostgreSQL rehearsal container if not explicitly configured
os.environ.setdefault("POSTGRES_USER", "crm_user")
os.environ.setdefault("POSTGRES_PASSWORD", "crm_rehearsal_password")
os.environ.setdefault("POSTGRES_DB", "crm_db")
os.environ.setdefault("POSTGRES_HOST", "127.0.0.1")
os.environ.setdefault("POSTGRES_PORT", "5432")
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "webcrm.settings")
django.setup()

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.test import Client
from common.models import Department
from sidecar.graph.builder import build_reasoning_graph
from sidecar.providers.mock import MockLLMProvider

User = get_user_model()


@pytest.fixture
def mock_provider():
    """Mock LLM provider returning deterministic content and simulated tokens."""
    return MockLLMProvider(default_text="Phase 05 baseline mock reasoning output.", simulated_tokens=85)


@pytest.fixture
def memory_checkpointer():
    """LangGraph in-memory checkpointer."""
    return MemorySaver()


@pytest.fixture
def reasoning_graph(mock_provider, memory_checkpointer):
    """Compiled LangGraph reasoning StateGraph."""
    return build_reasoning_graph(provider=mock_provider, checkpointer=memory_checkpointer)


@pytest.fixture
def standard_groups():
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


@pytest.fixture
def baseline_departments():
    """Creates isolated departments for scoping tests."""
    dept_sales = Department.objects.create(name="Sales Dept Baseline P06")
    dept_support = Department.objects.create(name="Support Dept Baseline P06")
    dept_eng = Department.objects.create(name="Eng Dept Baseline P06")
    return {
        'sales': dept_sales,
        'support': dept_support,
        'eng': dept_eng,
    }


@pytest.fixture
def client():
    """Standard Django test client."""
    return Client()
