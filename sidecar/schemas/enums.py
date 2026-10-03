"""
Enumerations for Sidecar DTO contracts.
"""

from enum import Enum


class SidecarAgentType(str, Enum):
    """Supported agent reasoning domains."""
    KNOWLEDGE_RETRIEVAL = "KNOWLEDGE_RETRIEVAL"
    OPERATIONS = "OPERATIONS"
    SALES_OUTREACH = "SALES_OUTREACH"


class SidecarActionType(str, Enum):
    """Supported action registry keys for proposals."""
    TASKS_CREATE_TASK = "tasks.create_task"
    CRM_CONVERT_REQUEST = "crm.convert_request"
    CRM_CREATE_LEAD = "crm.create_lead"
    CRM_LOG_NOTE = "crm.log_note"
    ESCALATE_HUMAN = "governance.escalate_human"


class ExecutionState(str, Enum):
    """Terminal or interruption states of the LangGraph execution."""
    COMPLETED = "COMPLETED"
    WAITING_HUMAN = "WAITING_HUMAN"
    FAILED = "FAILED"
    CANCELLED = "CANCELLED"
