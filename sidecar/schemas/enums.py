"""
Enumerations for Sidecar DTO contracts.
"""

from enum import Enum


class SidecarAgentType(str, Enum):
    """Supported agent reasoning domains."""
    KNOWLEDGE_RETRIEVAL = "KNOWLEDGE_RETRIEVAL"
    OPERATIONS = "OPERATIONS"
    SALES_OUTREACH = "SALES_OUTREACH"
    SALES_GUIDANCE = "SALES_GUIDANCE"
    SALES_DEAL_GUIDANCE = "SALES_DEAL_GUIDANCE"


class SidecarActionType(str, Enum):
    """Supported action registry keys for proposals."""
    TASKS_CREATE_TASK = "tasks.create_task"
    CRM_CONVERT_REQUEST = "crm.convert_request"
    CRM_CREATE_LEAD = "crm.create_lead"
    CRM_LOG_NOTE = "crm.log_note"
    ESCALATE_HUMAN = "governance.escalate_human"
    SALES_PRODUCT_FIT_DRAFT = "sales.product_fit_draft"
    CRM_UPDATE_DEAL_STAGE = "crm.update_deal_stage"
    CRM_CLOSE_DEAL = "crm.close_deal"
    DEAL_NEXT_STEP_DRAFT = "deal.next_step_draft"


class ExecutionState(str, Enum):
    """Terminal or interruption states of the LangGraph execution."""
    COMPLETED = "COMPLETED"
    WAITING_HUMAN = "WAITING_HUMAN"
    FAILED = "FAILED"
    CANCELLED = "CANCELLED"
