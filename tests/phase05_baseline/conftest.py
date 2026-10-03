"""
Pytest configuration and fixtures for Phase 05 baseline characterisation tests.
Captures baseline state of Phase 04 Sidecar, Control Plane, Policy Engine, and Ledger.
"""

import os
import django
import pytest
from langgraph.checkpoint.memory import MemorySaver

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "webcrm.settings")
django.setup()

from sidecar.graph.builder import build_reasoning_graph
from sidecar.providers.mock import MockLLMProvider


@pytest.fixture
def mock_provider():
    """Mock LLM provider returning deterministic content and tokens."""
    return MockLLMProvider(default_text="Phase 04 baseline mock reasoning output.", simulated_tokens=85)


@pytest.fixture
def memory_checkpointer():
    """LangGraph in-memory checkpointer."""
    return MemorySaver()


@pytest.fixture
def reasoning_graph(mock_provider, memory_checkpointer):
    """Compiled LangGraph reasoning StateGraph."""
    return build_reasoning_graph(provider=mock_provider, checkpointer=memory_checkpointer)
