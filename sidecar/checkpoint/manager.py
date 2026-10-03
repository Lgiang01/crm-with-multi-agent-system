"""
Isolated checkpointer manager for Sidecar.
INVAR-P04-01: Zero access to CRM database. Uses memory checkpointer.
"""

from typing import Any
from langgraph.checkpoint.memory import MemorySaver

_global_checkpointer = MemorySaver()


def get_checkpointer() -> Any:
    """Return isolated memory checkpointer instance."""
    return _global_checkpointer
