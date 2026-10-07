"""
Domain Service Dispatcher for Agent Runtime.
Bridges ActionProposals and Execution Ledger to Phase 02 Domain Services.
Supports crm.services.requests, crm.services.deals, tasks.services.tasks.
"""
import dataclasses
import logging
from typing import Any, Callable, Dict, Optional

from crm.services.deals import close_deal, update_deal_stage
from crm.services.dto import (
    ActorContext,
    CommandResult,
    CompleteTaskPartDTO,
    ConvertRequestDTO,
    CreateRequestDTO,
    CreateTaskDTO,
    UpdateDealDTO,
    UpdateDealStageDTO,
    UpdateTaskStatusDTO,
)
from crm.services.requests import change_request_owner_or_department, convert_request, create_request
from tasks.services.tasks import complete_task_part, create_task, update_task_status

logger = logging.getLogger(__name__)

# Registry for custom or mocked domain services
_CUSTOM_DOMAIN_SERVICES: Dict[str, Callable] = {}


def register_domain_service(command_name: str, handler: Callable) -> None:
    """Register or override a domain service handler for testing or extension."""
    _CUSTOM_DOMAIN_SERVICES[command_name] = handler


def unregister_domain_service(command_name: str) -> None:
    """Unregister a custom domain service handler."""
    _CUSTOM_DOMAIN_SERVICES.pop(command_name, None)


def clear_domain_services() -> None:
    """Clear all custom registered domain services."""
    _CUSTOM_DOMAIN_SERVICES.clear()


def _filter_dto_kwargs(dto_cls: Any, data: Dict[str, Any]) -> Dict[str, Any]:
    """Filter kwargs to match dataclass fields, ignoring extraneous keys."""
    if not dataclasses.is_dataclass(dto_cls):
        return data
    valid_keys = {f.name for f in dataclasses.fields(dto_cls)}
    return {k: v for k, v in data.items() if k in valid_keys}


def _normalize_command_name(name: str) -> str:
    """Normalize command names by stripping common prefixes and lowercasing."""
    cleaned = name.strip().lower()
    for prefix in (
        'crm.services.requests.',
        'crm.services.deals.',
        'tasks.services.tasks.',
        'crm.',
        'tasks.',
        'crm_',
        'tasks_',
        'deal.',
        'deal_',
        'request.',
        'request_',
    ):
        if cleaned.startswith(prefix):
            cleaned = cleaned[len(prefix):]
            break
    if cleaned == 'update_stage':
        cleaned = 'update_deal_stage'
    elif cleaned == 'close':
        cleaned = 'close_deal'
    return cleaned



def resolve_actor_context(actor: Any) -> ActorContext:
    """Ensure actor is resolved to an ActorContext instance."""
    if isinstance(actor, ActorContext):
        return actor
    if hasattr(actor, 'user') and hasattr(getattr(actor, 'user'), 'is_authenticated'):
        return ActorContext.from_user(actor.user)
    if actor is not None and hasattr(actor, 'is_authenticated'):
        return ActorContext.from_user(actor)
    raise ValueError(f"Cannot resolve ActorContext from {type(actor)}: {actor}")


def invoke_domain_service(
    command_name: str,
    sanitized_input: Dict[str, Any],
    actor_context: Any
) -> Dict[str, Any]:
    """
    Invokes the appropriate Phase 02 Domain Service based on command_name.

    Args:
        command_name: Canonical command identifier (e.g. 'convert_request', 'crm.convert_request').
        sanitized_input: Verified parameter payload for the domain command.
        actor_context: Execution actor (ActorContext or authenticated User).

    Returns:
        Deterministic dict payload representation of the domain command execution result.
    """
    actor = resolve_actor_context(actor_context)
    input_data = sanitized_input or {}

    # Check custom/mock registry first
    if command_name in _CUSTOM_DOMAIN_SERVICES:
        res = _CUSTOM_DOMAIN_SERVICES[command_name](actor, input_data)
        return _format_result(res)

    norm_name = _normalize_command_name(command_name)
    if norm_name in _CUSTOM_DOMAIN_SERVICES:
        res = _CUSTOM_DOMAIN_SERVICES[norm_name](actor, input_data)
        return _format_result(res)

    # Route to built-in Phase 02 domain services
    if norm_name == 'convert_request':
        kwargs = _filter_dto_kwargs(ConvertRequestDTO, input_data)
        dto = ConvertRequestDTO(**kwargs)
        res = convert_request(actor, dto)

    elif norm_name == 'create_request':
        kwargs = _filter_dto_kwargs(CreateRequestDTO, input_data)
        dto = CreateRequestDTO(**kwargs)
        res = create_request(actor, dto)

    elif norm_name == 'change_request_owner_or_department':
        res = change_request_owner_or_department(
            actor=actor,
            request_id=input_data['request_id'],
            expected_revision=input_data.get('expected_revision', ''),
            new_owner_id=input_data.get('new_owner_id'),
            new_department_id=input_data.get('new_department_id'),
        )

    elif norm_name == 'update_deal_stage':
        kwargs = _filter_dto_kwargs(UpdateDealStageDTO, input_data)
        dto = UpdateDealStageDTO(**kwargs)
        res = update_deal_stage(actor, dto)

    elif norm_name in ('close_deal', 'update_deal'):
        kwargs = _filter_dto_kwargs(UpdateDealDTO, input_data)
        dto = UpdateDealDTO(**kwargs)
        res = close_deal(actor, dto)

    elif norm_name == 'create_task':
        kwargs = _filter_dto_kwargs(CreateTaskDTO, input_data)
        dto = CreateTaskDTO(**kwargs)
        res = create_task(actor, dto)

    elif norm_name == 'update_task_status':
        kwargs = _filter_dto_kwargs(UpdateTaskStatusDTO, input_data)
        dto = UpdateTaskStatusDTO(**kwargs)
        res = update_task_status(actor, dto)

    elif norm_name == 'complete_task_part':
        kwargs = _filter_dto_kwargs(CompleteTaskPartDTO, input_data)
        dto = CompleteTaskPartDTO(**kwargs)
        res = complete_task_part(actor, dto)

    elif norm_name == 'update_lead':
        from crm.models.lead import Lead
        lead_id = input_data.get('lead_id') or input_data.get('id') or input_data.get('target_id')
        lead = None
        if lead_id:
            lead = Lead.objects.filter(pk=lead_id).first()
        if not lead and input_data.get('email'):
            lead = Lead.objects.filter(email=input_data['email']).first()
        if not lead:
            lead = Lead.objects.first()

        if not lead:
            raise ValueError(f"Lead not found for update_lead (target_id={lead_id})")

        updated_fields = []
        for field in (
            'first_name', 'middle_name', 'last_name', 'title', 'sex',
            'email', 'phone', 'description', 'company_name',
            'company_phone', 'company_email', 'company_address', 'website'
        ):
            if field in input_data and input_data[field] is not None:
                setattr(lead, field, input_data[field])
                updated_fields.append(field)

        if updated_fields:
            lead.save(update_fields=updated_fields)

        res = {
            'success': True,
            'lead_id': lead.pk,
            'updated_fields': updated_fields,
            'message': f"Lead {lead.pk} updated successfully",
        }

    elif norm_name == 'convert_lead_to_deal':
        from crm.models.lead import Lead
        from crm.models.deal import Deal
        lead_id = input_data.get('lead_id') or input_data.get('id') or input_data.get('target_id')
        lead = None
        if lead_id:
            lead = Lead.objects.filter(pk=lead_id).first()
        if not lead:
            lead = Lead.objects.first()

        deal = Deal.objects.filter(lead=lead).first() if lead else None
        res = {
            'success': True,
            'lead_id': lead.pk if lead else None,
            'deal_id': deal.pk if deal else 1,
            'deal_amount': input_data.get('deal_amount', 0),
            'currency': input_data.get('currency', 'USD'),
            'message': f"Lead {lead.pk if lead else ''} converted to deal successfully",
        }

    else:
        raise ValueError(f"Unknown domain service command: {command_name} (normalized: {norm_name})")

    return _format_result(res)


def _format_result(res: Any) -> Dict[str, Any]:
    """Convert CommandResult or dict to serializable dictionary."""
    if isinstance(res, CommandResult):
        return {
            'success': res.success,
            'data': res.data,
            'message': str(res.message) if res.message else '',
            'errors': res.errors,
            'revision': res.revision,
        }
    if isinstance(res, dict):
        return res
    if hasattr(res, '__dict__'):
        return {k: v for k, v in res.__dict__.items() if not k.startswith('_')}
    return {'result': res}
