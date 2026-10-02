"""
Request Domain Service (WP1).
Enforces Invariants: REQ-01, REQ-02, REQ-03, REQ-04, DEAL-03, PERM-01, PERM-02, PERM-03.
"""
from datetime import date
from typing import Optional
from django.apps import apps
from django.db import transaction
from django.utils.translation import gettext as _
from common.models import Department
from common.utils.helpers import (
    get_department_id,
    get_delta_date,
    get_formatted_short_date,
    USER_MODEL,
)
from crm.models import (
    Company,
    Contact,
    Currency,
    Deal,
    Lead,
    Output,
    Product,
    Request,
    Stage,
    CrmEmail,
)
from crm.services.dto import (
    ActorContext,
    CommandResult,
    CreateRequestDTO,
    ConvertRequestDTO,
    EntityNotFoundError,
    InvariantViolationError,
    PermissionDeniedError,
    StaleRevisionError,
    check_actor_permission,
    get_revision,
)
from crm.site.requestadmin import copy_files, FIRST_STEP


def create_request(actor: ActorContext, dto: CreateRequestDTO) -> CommandResult:
    """
    Creates a new Request.
    Enforces REQ-01: Never allow both contact and lead on the same Request.
    Enforces PERM-02: Operators cannot create requests outside their department.
    """
    # Enforce REQ-01
    if dto.contact_id and dto.lead_id:
        raise InvariantViolationError("REQ-01: Both contact and lead cannot be specified on the same Request.")

    # Determine department
    department_id = dto.department_id or actor.department_id
    if actor.is_operator and actor.department_id:
        if dto.department_id and dto.department_id != actor.department_id:
            raise PermissionDeniedError("PERM-02: Operator cannot create request in another department.")
        department_id = actor.department_id

    # Determine owner
    owner = actor.user
    if dto.owner_id and (actor.is_superuser or actor.is_manager or actor.is_chief):
        try:
            owner = USER_MODEL.objects.get(id=dto.owner_id)
        except USER_MODEL.DoesNotExist:
            raise EntityNotFoundError(f"User {dto.owner_id} does not exist.")

    # Contact / Lead resolution
    contact = None
    company = None
    lead = None

    if dto.contact_id:
        try:
            contact = Contact.objects.get(id=dto.contact_id)
            company = contact.company
        except Contact.DoesNotExist:
            raise EntityNotFoundError(f"Contact {dto.contact_id} does not exist.")

    if dto.company_id and not company:
        try:
            company = Company.objects.get(id=dto.company_id)
        except Company.DoesNotExist:
            raise EntityNotFoundError(f"Company {dto.company_id} does not exist.")

    if dto.lead_id:
        try:
            lead = Lead.objects.get(id=dto.lead_id)
        except Lead.DoesNotExist:
            raise EntityNotFoundError(f"Lead {dto.lead_id} does not exist.")

    with transaction.atomic():
        req = Request(
            request_for=dto.request_for,
            first_name=dto.first_name,
            last_name=dto.last_name,
            middle_name=dto.middle_name,
            email=dto.email,
            phone=dto.phone,
            company_name=dto.company_name or (company.full_name if company else ''),
            website=dto.website or (company.website if company else ''),
            country_id=dto.country_id,
            city_name=dto.city_name,
            lead_source_id=dto.lead_source_id,
            description=dto.raw_message or '',
            contact=contact,
            company=company,
            lead=lead,
            department_id=department_id,
            owner=owner,
            pending=dto.pending,
        )
        req.full_clean()
        req.save()

        if dto.product_ids:
            req.products.set(dto.product_ids)

    return CommandResult(
        success=True,
        data={
            'request_id': req.id,
            'ticket': req.ticket,
            'pending': req.pending,
            'department_id': req.department_id,
            'owner_id': req.owner_id,
        },
        message=_("Request created successfully."),
        revision=get_revision(req),
    )


def convert_request(actor: ActorContext, dto: ConvertRequestDTO) -> CommandResult:
    """
    Converts an existing Request into a Deal.
    Enforces REQ-02: Pre-conditions: pending=True, deal is None, duplicate=False, case=False.
    Enforces REQ-04: expected_revision must match current revision.
    Enforces DEAL-03: Products linked via Output intermediary, no direct M2M on Deal.
    Enforces PERM-03: Mọi write action phải đi qua clarify_permission check.
    """
    with transaction.atomic():
        try:
            req = Request.objects.select_for_update().get(id=dto.request_id)
        except Request.DoesNotExist:
            raise EntityNotFoundError(f"Request {dto.request_id} does not exist.")

        # Check permissions
        if not check_actor_permission(actor, req):
            raise PermissionDeniedError("PERM-03: Actor does not have permission to convert this Request.")

        # Enforce REQ-04: Stale revision check
        current_rev = get_revision(req)
        if dto.expected_revision and dto.expected_revision != current_rev:
            raise StaleRevisionError(
                f"REQ-04: Stale revision. Expected {dto.expected_revision}, got {current_rev}."
            )

        # Enforce REQ-02: Pre-condition checks
        if not req.pending or req.deal is not None or req.duplicate or req.case:
            raise InvariantViolationError(
                "REQ-02: Pre-conditions for Deal conversion not met: "
                f"pending={req.pending}, deal={req.deal_id}, duplicate={req.duplicate}, case={req.case}."
            )

        # Determine department & stage
        dept_id = req.department_id or get_department_id(req.owner)
        if dto.target_stage_id:
            try:
                stage = Stage.objects.get(id=dto.target_stage_id, department_id=dept_id)
            except Stage.DoesNotExist:
                raise InvariantViolationError(
                    f"Target stage {dto.target_stage_id} does not belong to department {dept_id}."
                )
        else:
            stage = Stage.objects.filter(department_id=dept_id, default=True).first()
            if not stage:
                stage = Stage.objects.filter(department_id=dept_id).first()

        # Determine currency
        currency_id = None
        if dept_id:
            dept_obj = Department.objects.filter(id=dept_id).first()
            if dept_obj and dept_obj.default_currency_id:
                currency_id = dept_obj.default_currency_id
        if not currency_id:
            state_curr = Currency.objects.filter(is_state_currency=True).first()
            currency_id = state_curr.id if state_curr else Currency.objects.first().id

        date_str = get_formatted_short_date()
        msg_str = _("Request")

        deal = Deal(
            name=req.request_for,
            request=req,
            department_id=dept_id,
            ticket=req.ticket,
            description=req.remark or '',
            next_step=FIRST_STEP,
            next_step_date=get_delta_date(1),
            stage=stage,
            owner=req.owner,
            co_owner=req.co_owner,
            currency_id=currency_id,
            stages_dates=f'{date_str} - {stage}\n' if stage else '',
            workflow=f'{date_str} - {msg_str}\n',
        )

        # Copy counterparty references
        if req.contact:
            deal.contact = req.contact
            deal.company = req.contact.company or req.company
            if deal.company:
                deal.country = deal.company.country
                deal.city = deal.company.city
        elif req.lead:
            deal.lead = req.lead
            deal.country = req.lead.country
            deal.city = req.lead.city
        elif req.company:
            deal.company = req.company
            deal.country = req.company.country
            deal.city = req.company.city

        deal.save()

        # Copy attachments if any
        copy_files(req, deal)

        # Enforce DEAL-03: Deal links Product via Output intermediary
        for prod in req.products.all():
            Output.objects.create(
                deal=deal,
                product=prod,
                quantity=1,
            )

        # Link deal to Request and close pending
        req.deal = deal
        req.pending = False
        req.save(update_fields=['deal', 'pending', 'update_date'])

        # Cascade deal linking to unlinked inquiry emails with matching ticket
        CrmEmail.objects.filter(
            ticket=req.ticket,
            deal__isnull=True
        ).update(deal=deal)

    return CommandResult(
        success=True,
        data={
            'deal_id': deal.id,
            'request_id': req.id,
            'deal_name': deal.name,
            'stage_id': deal.stage_id,
            'department_id': deal.department_id,
        },
        message=_("Request converted to Deal successfully."),
        revision=get_revision(req),
    )


def change_request_owner_or_department(
    actor: ActorContext,
    request_id: int,
    expected_revision: str,
    new_owner_id: Optional[int] = None,
    new_department_id: Optional[int] = None,
) -> CommandResult:
    """
    Changes Request owner and/or department.
    Enforces REQ-03: Cascade to lead, deal, contact, company, CrmEmail.
    Enforces REQ-04: expected_revision check.
    Enforces PERM-02, PERM-03.
    """
    with transaction.atomic():
        try:
            req = Request.objects.select_for_update().get(id=request_id)
        except Request.DoesNotExist:
            raise EntityNotFoundError(f"Request {request_id} does not exist.")

        if not check_actor_permission(actor, req):
            raise PermissionDeniedError("PERM-03: Actor does not have permission to modify this Request.")

        current_rev = get_revision(req)
        if expected_revision and expected_revision != current_rev:
            raise StaleRevisionError(
                f"REQ-04: Stale revision. Expected {expected_revision}, got {current_rev}."
            )

        attrs_to_cascade = []
        update_fields = ['update_date']

        if new_department_id is not None and new_department_id != req.department_id:
            if actor.is_operator and actor.department_id != new_department_id:
                raise PermissionDeniedError("PERM-02: Operator cannot transfer request across departments.")
            req.department_id = new_department_id
            update_fields.append('department')
            attrs_to_cascade.append('department')

        if new_owner_id is not None and new_owner_id != req.owner_id:
            try:
                new_owner = USER_MODEL.objects.get(id=new_owner_id)
            except USER_MODEL.DoesNotExist:
                raise EntityNotFoundError(f"User {new_owner_id} does not exist.")
            req.owner = new_owner
            update_fields.append('owner')
            # Only cascade owner if new_owner has manager role
            if new_owner.groups.filter(name='managers').exists():
                attrs_to_cascade.append('owner')

        req.save(update_fields=update_fields)

        # Enforce REQ-03: Cascade to lead, deal, contact, company, CrmEmail
        if attrs_to_cascade:
            for field in ('lead', 'deal', 'contact'):
                fk_obj = getattr(req, field)
                if fk_obj:
                    for attr in attrs_to_cascade:
                        setattr(fk_obj, attr, getattr(req, attr))
                    fk_obj.save(update_fields=[*attrs_to_cascade])
                    if field == 'contact' and fk_obj.company:
                        company = fk_obj.company
                        for attr in attrs_to_cascade:
                            setattr(company, attr, getattr(req, attr))
                        company.save(update_fields=[*attrs_to_cascade])

            # Cascade to emails
            email_kwargs = {attr: getattr(req, attr) for attr in attrs_to_cascade}
            CrmEmail.objects.filter(
                request=req,
                incoming=True,
                inquiry=True
            ).update(**email_kwargs)

    return CommandResult(
        success=True,
        data={
            'request_id': req.id,
            'owner_id': req.owner_id,
            'department_id': req.department_id,
            'cascaded_attributes': attrs_to_cascade,
        },
        message=_("Request owner/department updated and cascaded successfully."),
        revision=get_revision(req),
    )
