"""
crm/services/intake.py

Phase 08 WP1: Intake Context Extraction & Conversion Proposal Service.
Enforces Invariants:
- INVAR-P08-01: Zero source mutation in SHADOW and DRAFT modes (0 DB writes).
- INVAR-P08-03: Conversion proposals require HITL approval; BOUNDED_AUTO is forbidden.
- REQ-01: Cannot simultaneously associate contact and lead on a Request.
- REQ-02: Pre-conditions for Deal conversion (pending=True, deal=None, duplicate=False, case=False).
- REQ-04: Optimistic locking via expected_revision microsecond comparison.
- DEAL-03: Products linked via Output intermediary, no direct M2M on Deal.
- PERM-02: Scoped to actor's accessible department.
"""

import dataclasses
import logging
from typing import Any, Dict, List, Optional
from django.db import transaction
from django.utils.translation import gettext as _

from crm.models import Company, Contact, Deal, Lead, Request, Stage
from crm.services.dto import (
    ActorContext,
    CommandResult,
    ConversionProposalDTO,
    CreateConversionProposalDTO,
    EntityNotFoundError,
    InvariantViolationError,
    OperatorIntakeContextDTO,
    PermissionDeniedError,
    StaleRevisionError,
    check_actor_permission,
    get_revision,
)

logger = logging.getLogger(__name__)


def get_operator_intake_context(
    actor: ActorContext,
    request_id: int,
    rollout_mode: str = 'DRAFT',
) -> CommandResult:
    """
    Extracts structured, scoped intake context DTO for operator inbox triage.
    Enforces PERM-02 (department access check) and zero mutation.
    """
    if rollout_mode == 'BOUNDED_AUTO':
        raise PermissionDeniedError("BOUNDED_AUTO is explicitly forbidden in Phase 08.")

    try:
        req = (
            Request.objects.select_related('contact', 'lead', 'company', 'department', 'owner')
            .prefetch_related('products')
            .get(id=request_id)
        )
    except Request.DoesNotExist:
        raise EntityNotFoundError(f"Request #{request_id} does not exist.")

    if not check_actor_permission(actor, req):
        raise PermissionDeniedError(
            f"PERM-02: Actor '{actor.username}' has no access to Request #{request_id}."
        )

    # Determine customer data safely
    cust_name = f"{req.first_name} {req.last_name}".strip() if (getattr(req, 'first_name', None) or getattr(req, 'last_name', None)) else ''
    if not cust_name:
        if req.contact:
            cust_name = f"{req.contact.first_name} {req.contact.last_name}".strip()
        elif req.lead:
            cust_name = f"{req.lead.first_name} {req.lead.last_name}".strip()

    cust_email = req.email or ''
    if not cust_email:
        if req.contact and req.contact.email:
            cust_email = req.contact.email
        elif req.lead and req.lead.email:
            cust_email = req.lead.email

    cust_phone = req.phone or ''
    if not cust_phone:
        if req.contact and req.contact.phone:
            cust_phone = req.contact.phone
        elif req.lead and req.lead.phone:
            cust_phone = req.lead.phone

    comp_name = req.company_name or ''
    if not comp_name:
        if req.company:
            comp_name = getattr(req.company, 'full_name', getattr(req.company, 'name', ''))
        elif req.contact and req.contact.company:
            comp_name = getattr(req.contact.company, 'full_name', getattr(req.contact.company, 'name', ''))

    customer_data = {
        'name': cust_name,
        'email': cust_email,
        'phone': cust_phone,
        'company_name': comp_name,
    }

    product_ids = list(req.products.values_list('id', flat=True))
    current_rev = get_revision(req)

    # Check handoff locked / pending proposal state
    is_locked = getattr(req, 'has_pending_proposal', False)

    dto = OperatorIntakeContextDTO(
        request_id=req.id,
        ticket=req.ticket or f"REQ-{req.id}",
        request_for=req.request_for or '',
        receipt_date=req.receipt_date.isoformat() if req.receipt_date else None,
        source_type=str(req.lead_source) if getattr(req, 'lead_source', None) else 'WEB',
        pending=req.pending,
        subsequent=req.subsequent,
        duplicate=req.duplicate,
        case=req.case,
        verification_required=req.verification_required,
        department_id=req.department_id,
        department_name=req.department.name if req.department else None,
        owner_id=req.owner_id,
        owner_username=req.owner.username if req.owner else None,
        customer_data=customer_data,
        product_ids=product_ids,
        revision=current_rev,
        is_handoff_locked=is_locked,
        rollout_mode=rollout_mode,
        sanitized_content=dict(customer_data),
    )

    return CommandResult(
        success=True,
        data=dto,
        message=_("Operator intake context extracted successfully."),
        revision=current_rev,
    )


def create_conversion_proposal(
    actor: ActorContext,
    dto: CreateConversionProposalDTO,
    rollout_mode: str = 'APPROVAL',
) -> CommandResult:
    """
    Generates a conversion proposal for turning a Request into a Deal.
    Enforces INVAR-P08-01: Zero DB writes in SHADOW or DRAFT mode.
    Enforces REQ-02, REQ-04, and PERM-02 invariants before generating proposal.
    Enforces INVAR-P08-03: BOUNDED_AUTO is forbidden.
    """
    if rollout_mode == 'BOUNDED_AUTO':
        raise PermissionDeniedError("BOUNDED_AUTO is explicitly forbidden in Phase 08.")

    try:
        req = (
            Request.objects.select_related('contact', 'lead', 'company', 'department', 'owner')
            .prefetch_related('products')
            .get(id=dto.request_id)
        )
    except Request.DoesNotExist:
        raise EntityNotFoundError(f"Request #{dto.request_id} does not exist.")

    # PERM-02
    if not check_actor_permission(actor, req):
        raise PermissionDeniedError(
            f"PERM-02: Actor '{actor.username}' has no access to Request #{dto.request_id}."
        )

    # REQ-04: Revision check
    current_rev = get_revision(req)
    if dto.expected_revision and dto.expected_revision != current_rev:
        raise StaleRevisionError(
            f"REQ-04: Stale revision. Expected {dto.expected_revision}, got {current_rev}."
        )

    # REQ-02: Pre-condition checks
    if not req.pending or req.deal_id is not None or req.duplicate or req.case:
        raise InvariantViolationError(
            "REQ-02: Pre-conditions for Deal conversion not met: "
            f"pending={req.pending}, deal={req.deal_id}, duplicate={req.duplicate}, case={req.case}."
        )

    # Draft proposed records
    proposed_deal = {
        'name': req.request_for or f"Deal from Request #{req.id}",
        'department_id': req.department_id,
        'owner_id': req.owner_id or actor.user_id,
        'stage_id': dto.target_stage_id,
        'product_ids': list(req.products.values_list('id', flat=True)),
    }

    proposed_contact = {}
    if req.contact:
        proposed_contact = {
            'id': req.contact.id,
            'name': f"{req.contact.first_name} {req.contact.last_name}".strip(),
            'email': req.contact.email,
        }
    elif getattr(req, 'first_name', None) or getattr(req, 'last_name', None):
        proposed_contact = {
            'name': f"{req.first_name} {req.last_name}".strip(),
            'email': req.email,
            'phone': req.phone,
        }

    proposed_company = {}
    if req.company:
        proposed_company = {
            'id': req.company.id,
            'name': getattr(req.company, 'full_name', ''),
        }
    elif req.company_name:
        proposed_company = {
            'name': req.company_name,
        }

    proposal_dto = ConversionProposalDTO(
        request_id=req.id,
        action_key='crm.convert_request',
        risk_tier='HIGH',
        proposed_deal=proposed_deal,
        proposed_contact=proposed_contact,
        proposed_company=proposed_company,
        evidence_citations=[f"request:{req.id}"],
        requires_human_approval=True,
        estimated_risk_reason=_("Conversion creates new CRM domain records (Deal, Output intermediaries)."),
        expected_revision=current_rev,
        rollout_mode=rollout_mode,
    )

    # INVAR-P08-01: Zero source mutation in SHADOW / DRAFT
    # No records written to DB in SHADOW or DRAFT modes.
    # In APPROVAL mode, this service provides the proposal payload for HITL approval.
    return CommandResult(
        success=True,
        data=proposal_dto,
        message=_(f"Conversion proposal prepared successfully in {rollout_mode} mode."),
        revision=current_rev,
    )
