"""
agent_runtime/services/workspace_projection.py

Phase 06 WP2: Sales My Work and Operator Inbox Read Models & Workspace Projections.
Enforces:
- Immutable Projected DTOs (@dataclass(frozen=True)): ProjectedDeal, ProjectedRequest, ProjectedTask.
- PII and Sensitive Field Redaction via RedactionService.redact_dict().
- Multi-currency separation without conversion (Independent Currency Totals).
- High-performance aggregation avoiding N+1 queries.
- Zero raw ORM QuerySet exposure.
"""

from dataclasses import asdict, dataclass
from decimal import Decimal
from typing import Any, Dict, Iterable, List, Optional
from django.db.models import Count, Sum
from django.urls import reverse

from agent_runtime.policy.actor_context import ActorContext
from agent_runtime.services.redaction import RedactionService
from common.utils.helpers import get_department_id
from crm.services.dto import get_revision

# Standard ISO-to-symbol mapping for common currencies
CURRENCY_SYMBOLS: Dict[str, str] = {
    "USD": "$",
    "VND": "₫",
    "EUR": "€",
    "GBP": "£",
    "JPY": "¥",
    "AUD": "A$",
    "CAD": "C$",
}


def resolve_currency_symbol(currency: Any) -> str:
    """Resolve display symbol for currency with graceful fallback."""
    if not currency:
        return "₫"
    if hasattr(currency, "symbol") and getattr(currency, "symbol", None):
        return str(currency.symbol)
    name = getattr(currency, "name", "") or ""
    return CURRENCY_SYMBOLS.get(name.upper(), name or "₫")


@dataclass(frozen=True)
class ProjectedDeal:
    """
    Projected, redacted, and permission-annotated view of a CRM Deal.
    Enforces immutable frozen DTO contract.
    """
    id: int
    name: str
    ticket: str
    stage_id: Optional[int]
    stage_name: Optional[str]
    next_step: str
    next_step_date: Optional[str]
    amount: str
    currency_code: Optional[str]
    currency_symbol: Optional[str]
    owner_username: Optional[str]
    co_owner_username: Optional[str]
    active: bool
    important: bool
    update_date: Optional[str]
    target_revision: str
    admin_url: str

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

    def __getitem__(self, item: str) -> Any:
        try:
            return getattr(self, item)
        except AttributeError:
            raise KeyError(item)

    def get(self, item: str, default: Any = None) -> Any:
        return getattr(self, item, default)

    def keys(self):
        return [f.name for f in self.__dataclass_fields__.values()]

    def values(self):
        return [getattr(self, f.name) for f in self.__dataclass_fields__.values()]

    def items(self):
        return [(f.name, getattr(self, f.name)) for f in self.__dataclass_fields__.values()]

    def __contains__(self, item: str) -> bool:
        return hasattr(self, item)


@dataclass(frozen=True)
class ProjectedRequest:
    """
    Projected, redacted, and permission-annotated view of a CRM Request.
    Enforces immutable frozen DTO contract.
    """
    id: int
    ticket: str
    request_for: str
    lead_source_name: Optional[str]
    client_type: Optional[str]
    pending: bool
    subsequent: bool
    duplicate: bool
    verification_required: bool
    receipt_date: Optional[str]
    creation_date: Optional[str]
    owner_username: Optional[str]
    department_name: Optional[str]
    target_revision: str
    admin_url: str

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

    def __getitem__(self, item: str) -> Any:
        try:
            return getattr(self, item)
        except AttributeError:
            raise KeyError(item)

    def get(self, item: str, default: Any = None) -> Any:
        return getattr(self, item, default)

    def keys(self):
        return [f.name for f in self.__dataclass_fields__.values()]

    def values(self):
        return [getattr(self, f.name) for f in self.__dataclass_fields__.values()]

    def items(self):
        return [(f.name, getattr(self, f.name)) for f in self.__dataclass_fields__.values()]

    def __contains__(self, item: str) -> bool:
        return hasattr(self, item)


@dataclass(frozen=True)
class ProjectedTask:
    """
    Projected, redacted, and permission-annotated view of a Task.
    Enforces immutable frozen DTO contract.
    """
    id: int
    name: str
    priority_label: str
    stage_name: Optional[str]
    due_date: Optional[str]
    next_step: str
    next_step_date: Optional[str]
    owner_username: Optional[str]
    target_revision: str
    admin_url: str

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

    def __getitem__(self, item: str) -> Any:
        try:
            return getattr(self, item)
        except AttributeError:
            raise KeyError(item)

    def get(self, item: str, default: Any = None) -> Any:
        return getattr(self, item, default)

    def keys(self):
        return [f.name for f in self.__dataclass_fields__.values()]

    def values(self):
        return [getattr(self, f.name) for f in self.__dataclass_fields__.values()]

    def items(self):
        return [(f.name, getattr(self, f.name)) for f in self.__dataclass_fields__.values()]

    def __contains__(self, item: str) -> bool:
        return hasattr(self, item)


class WorkspaceProjectionService:
    """
    Projection service for Sales and Operator workspaces.
    Projects ORM QuerySets into immutable, redacted, UI/API-safe DTO dictionaries.
    """

    @classmethod
    def project_deals(
        cls,
        queryset: Iterable[Any],
        actor_ctx: ActorContext,
        request: Optional[Any] = None,
    ) -> List[Dict[str, Any]]:
        """
        Project Deal queryset into ACL-filtered, PII-redacted ProjectedDeal dictionary representations.
        """
        projected_items: List[Dict[str, Any]] = []

        for deal in queryset:
            # Currency resolution
            curr_code = deal.currency.name if deal.currency else None
            curr_symbol = resolve_currency_symbol(deal.currency) if deal.currency else "₫"

            # Amount formatted to decimal string
            if deal.amount is not None:
                amt_str = f"{Decimal(deal.amount):.2f}"
            else:
                amt_str = "0.00"

            # Admin URL
            try:
                admin_url = reverse("site:crm_deal_change", args=(deal.id,))
            except Exception:
                admin_url = f"/crm/deal/{deal.id}/change/"

            # Deterministic revision
            target_revision = get_revision(deal)

            # Dates
            next_step_date_str = (
                deal.next_step_date.isoformat()
                if getattr(deal, "next_step_date", None)
                else None
            )
            update_date_str = (
                deal.update_date.isoformat()
                if getattr(deal, "update_date", None)
                else None
            )

            proj = ProjectedDeal(
                id=deal.id,
                name=deal.name or "",
                ticket=deal.ticket or "",
                stage_id=deal.stage_id if getattr(deal, "stage_id", None) else (deal.stage.id if getattr(deal, "stage", None) else None),
                stage_name=deal.stage.name if getattr(deal, "stage", None) else None,
                next_step=deal.next_step or "",
                next_step_date=next_step_date_str,
                amount=amt_str,
                currency_code=curr_code,
                currency_symbol=curr_symbol,
                owner_username=deal.owner.username if getattr(deal, "owner", None) else None,
                co_owner_username=deal.co_owner.username if getattr(deal, "co_owner", None) else None,
                active=bool(deal.active),
                important=bool(deal.important),
                update_date=update_date_str,
                target_revision=target_revision,
                admin_url=admin_url,
            )

            # Redaction based on actor_ctx and target department
            target_dept_id = getattr(deal, "department_id", None)
            if target_dept_id is None and getattr(deal, "department", None):
                target_dept_id = deal.department.id
            if target_dept_id is None and getattr(deal, "owner", None):
                target_dept_id = get_department_id(deal.owner)

            redacted_data = RedactionService.redact_dict(
                proj.to_dict(),
                actor=actor_ctx,
                target_department_id=target_dept_id,
            )
            # Ensure business currency amount is preserved for Sales Workspace
            redacted_data["amount"] = amt_str
            try:
                redacted_data["amount_formatted"] = f"{Decimal(amt_str):,.2f}"
            except Exception:
                redacted_data["amount_formatted"] = amt_str
            projected_items.append(redacted_data)

        return projected_items

    @classmethod
    def project_requests(
        cls,
        queryset: Iterable[Any],
        actor_ctx: ActorContext,
        request: Optional[Any] = None,
    ) -> List[Dict[str, Any]]:
        """
        Project Request queryset into ACL-filtered, PII-redacted ProjectedRequest dictionary representations.
        """
        projected_items: List[Dict[str, Any]] = []

        for req in queryset:
            lead_source_name = (
                req.lead_source.name if getattr(req, "lead_source", None) else None
            )

            # Resolve client type across request, lead, company
            client_type_str: Optional[str] = None
            if getattr(req, "client_type", None):
                client_type_str = str(req.client_type)
            elif getattr(req, "lead", None) and getattr(req.lead, "type", None):
                client_type_str = (
                    getattr(req.lead.type, "name", None) or str(req.lead.type)
                )
            elif getattr(req, "company", None) and getattr(req.company, "type", None):
                client_type_str = (
                    getattr(req.company.type, "name", None) or str(req.company.type)
                )
            elif getattr(req, "type", None):
                client_type_str = (
                    getattr(req.type, "name", None) or str(req.type)
                )

            dept_name = (
                req.department.name if getattr(req, "department", None) else None
            )
            owner_username = (
                req.owner.username if getattr(req, "owner", None) else None
            )

            try:
                admin_url = reverse("site:crm_request_change", args=(req.id,))
            except Exception:
                admin_url = f"/crm/request/{req.id}/change/"

            target_revision = get_revision(req)

            receipt_date_str = (
                req.receipt_date.isoformat()
                if getattr(req, "receipt_date", None)
                else None
            )
            creation_date_str = (
                req.creation_date.isoformat()
                if getattr(req, "creation_date", None)
                else None
            )

            proj = ProjectedRequest(
                id=req.id,
                ticket=req.ticket or "",
                request_for=req.request_for or "",
                lead_source_name=lead_source_name,
                client_type=client_type_str,
                pending=bool(req.pending),
                subsequent=bool(req.subsequent),
                duplicate=bool(req.duplicate),
                verification_required=bool(req.verification_required),
                receipt_date=receipt_date_str,
                creation_date=creation_date_str,
                owner_username=owner_username,
                department_name=dept_name,
                target_revision=target_revision,
                admin_url=admin_url,
            )

            # Redaction based on actor_ctx and target department
            target_dept_id = getattr(req, "department_id", None)
            if target_dept_id is None and getattr(req, "department", None):
                target_dept_id = req.department.id
            if target_dept_id is None and getattr(req, "owner", None):
                target_dept_id = get_department_id(req.owner)

            redacted_data = RedactionService.redact_dict(
                proj.to_dict(),
                actor=actor_ctx,
                target_department_id=target_dept_id,
            )
            projected_items.append(redacted_data)

        return projected_items

    @classmethod
    def project_tasks(
        cls,
        queryset: Iterable[Any],
        actor_ctx: ActorContext,
        request: Optional[Any] = None,
    ) -> List[Dict[str, Any]]:
        """
        Project Task queryset into ACL-filtered, PII-redacted ProjectedTask dictionary representations.
        """
        projected_items: List[Dict[str, Any]] = []

        for task in queryset:
            priority_label = (
                task.get_priority_display()
                if hasattr(task, "get_priority_display")
                else str(task.priority)
            )
            stage_name = task.stage.name if getattr(task, "stage", None) else None
            owner_username = (
                task.owner.username if getattr(task, "owner", None) else None
            )

            try:
                admin_url = reverse("site:tasks_task_change", args=(task.id,))
            except Exception:
                admin_url = f"/tasks/task/{task.id}/change/"

            target_revision = get_revision(task)

            due_date_str = (
                task.due_date.isoformat() if getattr(task, "due_date", None) else None
            )
            next_step_date_str = (
                task.next_step_date.isoformat()
                if getattr(task, "next_step_date", None)
                else None
            )

            proj = ProjectedTask(
                id=task.id,
                name=task.name or "",
                priority_label=priority_label,
                stage_name=stage_name,
                due_date=due_date_str,
                next_step=task.next_step or "",
                next_step_date=next_step_date_str,
                owner_username=owner_username,
                target_revision=target_revision,
                admin_url=admin_url,
            )

            target_dept_id = getattr(task, "department_id", None)
            if target_dept_id is None and getattr(task, "owner", None):
                target_dept_id = get_department_id(task.owner)

            redacted_data = RedactionService.redact_dict(
                proj.to_dict(),
                actor=actor_ctx,
                target_department_id=target_dept_id,
            )
            projected_items.append(redacted_data)

        return projected_items

    @classmethod
    def build_sales_funnel(
        cls,
        deals_qs: Any,
        stages_qs: Any,
    ) -> List[Dict[str, Any]]:
        """
        Compute sales funnel with multi-currency separation.
        Rules:
        - NEVER sum amounts across different currencies (no mixed additions).
        - Single aggregation query to prevent N+1 queries.
        - Output list with structure:
          {'stage': stg.name, 'index': stg.index_number, 'count': count, 'totals_by_currency': {'₫': '100000000.00', '$': '5000.00'}}
        """
        # Execute single aggregation query grouped by stage_id and currency
        aggregated = (
            deals_qs
            .values("stage_id", "currency_id", "currency__name")
            .annotate(
                deal_count=Count("id"),
                total_amount=Sum("amount"),
            )
        )

        stage_metrics: Dict[int, Dict[str, Any]] = {}
        for row in aggregated:
            stg_id = row["stage_id"]
            if stg_id not in stage_metrics:
                stage_metrics[stg_id] = {"count": 0, "totals": {}}

            stage_metrics[stg_id]["count"] += row["deal_count"]

            code = (row["currency__name"] or "").upper()
            symbol = CURRENCY_SYMBOLS.get(code, code or "₫")

            amt = Decimal(row["total_amount"] or 0)
            stage_metrics[stg_id]["totals"][symbol] = (
                stage_metrics[stg_id]["totals"].get(symbol, Decimal(0)) + amt
            )

        funnel: List[Dict[str, Any]] = []
        for stg in stages_qs:
            entry = stage_metrics.get(stg.id, {"count": 0, "totals": {}})
            totals_by_curr = {
                sym: f"{val:.2f}" for sym, val in entry["totals"].items()
            }
            funnel.append({
                "stage": stg.name,
                "stage_name": stg.name,
                "index": stg.index_number,
                "count": entry["count"],
                "totals_by_currency": totals_by_curr,
                "currency_breakdown": totals_by_curr,
            })

        return funnel
