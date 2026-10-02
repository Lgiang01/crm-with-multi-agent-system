"""
Adapters for CRM ModelAdmins to Domain Services.
Gated by settings.CRM_DOMAIN_SERVICES_ENABLED.
Enforces Invariants: REQ-01..04, DEAL-01..05, PERM-01..03.
"""
from typing import Any
from django.conf import settings
from django.contrib import messages
from django.utils.translation import gettext as _
from crm.models import Output, Payment, Request, Deal, Stage, ClosingReason, CrmEmail
from crm.services.dto import (
    ActorContext,
    ConvertRequestDTO,
    UpdateDealDTO,
    UpdateDealStageDTO,
    get_revision,
)
from crm.services.requests import (
    change_request_owner_or_department,
    convert_request,
)
from crm.services.deals import (
    close_deal,
    update_deal_stage,
)


def execute_request_admin_save_model(model_admin: Any, request: Any, obj: Any, form: Any, change: bool) -> bool:
    """
    Hook for RequestAdmin.save_model when CRM_DOMAIN_SERVICES_ENABLED is True.
    """
    from crm.site.requestadmin import parse_contacts_name
    parse_contacts_name(obj)
    if not change:
        model_admin.set_owner(request, obj)
        if request.user.is_manager:
            obj.subsequent = True

    if '_close-case' in request.POST or ('duplicate' in form.changed_data and obj.duplicate):
        obj.pending = False
    elif '_activate-case' in request.POST:
        obj.pending = True
    # Note: If _create-deal is in request.POST, obj.pending remains True in save_model,
    # and convert_request service will validate REQ-02 (pending=True) and atomically
    # transition pending to False in save_related.

    # Preserve base form & counterparty population logic
    if not obj.pending:
        if not obj.owner:
            obj.owner = request.user
        if not any((obj.contact, obj.lead)):
            obj.get_or_create_contact_or_lead()
        if obj.company:
            company = obj.company
        else:
            if obj.contact:
                company = obj.contact.company
                obj.company = company

        if company:
            if not obj.company_name:
                obj.company_name = company.full_name
            if not obj.country:
                obj.country = company.country
            if not obj.city:
                obj.city = company.city
    else:
        if not any((obj.contact, obj.lead)):
            obj.find_contact_or_lead()
        if obj.contact:
            obj.company_id = obj.contact.company_id
        if not obj.company:
            obj.find_company()

    super(type(model_admin), model_admin).save_model(request, obj, form, change)
    return True


def execute_request_admin_save_related(model_admin: Any, request: Any, form: Any, formsets: Any, change: bool) -> bool:
    """
    Hook for RequestAdmin.save_related when CRM_DOMAIN_SERVICES_ENABLED is True.
    Delegates cascade updates and deal conversion to Domain Services.
    """
    super(type(model_admin), model_admin).save_related(request, form, formsets, change)
    obj = form.instance
    actor = ActorContext.from_user(request.user)

    if not obj.products.exists():
        messages.warning(request, _("Specify products"))

    # Enforce REQ-03 via change_request_owner_or_department service
    owner_changed = 'owner' in form.changed_data
    dept_changed = 'department' in form.changed_data
    if owner_changed or dept_changed:
        new_owner_id = obj.owner_id if owner_changed else None
        new_dept_id = obj.department_id if dept_changed else None
        change_request_owner_or_department(
            actor=actor,
            request_id=obj.id,
            expected_revision=get_revision(obj),
            new_owner_id=new_owner_id,
            new_department_id=new_dept_id,
        )

    # Enforce REQ-02 via convert_request service
    if '_create-deal' in request.POST:
        if not any((obj.deal is not None, obj.duplicate, obj.case)):
            dto = ConvertRequestDTO(
                request_id=obj.id,
                expected_revision=get_revision(obj),
            )
            res = convert_request(actor, dto)
            if res.success and 'deal_id' in res.data:
                obj.refresh_from_db()
                deal = obj.deal
                messages.success(
                    request,
                    _("The Deal “%(name)s” was added successfully.") % {'name': deal.name}
                )

    return True


def execute_deal_admin_save_model(model_admin: Any, request: Any, obj: Any, form: Any, change: bool) -> bool:
    """
    Hook for DealAdmin.save_model when CRM_DOMAIN_SERVICES_ENABLED is True.
    Delegates stage transitions and deal closing to Domain Services.
    """
    actor = ActorContext.from_user(request.user)

    if change:
        service_invoked = False
        # Enforce DEAL-01, DEAL-04, DEAL-05 via update_deal_stage service
        if 'stage' in form.changed_data and obj.stage_id:
            dto = UpdateDealStageDTO(
                deal_id=obj.id,
                target_stage_id=obj.stage_id,
                expected_revision=get_revision(obj),
            )
            update_deal_stage(actor, dto)
            service_invoked = True

        # Enforce DEAL-02 via close_deal service
        if 'closing_reason' in form.changed_data or ('active' in form.changed_data and not obj.active):
            dto = UpdateDealDTO(
                deal_id=obj.id,
                expected_revision=get_revision(obj),
                closing_reason_id=obj.closing_reason_id,
                active=obj.active,
            )
            close_deal(actor, dto)
            service_invoked = True

        if service_invoked:
            db_deal = Deal.objects.get(id=obj.id)
            obj.win_closing_date = db_deal.win_closing_date
            obj.stages_dates = db_deal.stages_dates
            obj.workflow = db_deal.workflow
            obj.active = db_deal.active
            obj.closing_date = db_deal.closing_date
            obj.stage = db_deal.stage

    super(type(model_admin), model_admin).save_model(request, obj, form, change)
    return True


def execute_deal_admin_save_related(model_admin: Any, request: Any, form: Any, formsets: Any, change: bool) -> bool:
    """
    Hook for DealAdmin.save_related when CRM_DOMAIN_SERVICES_ENABLED is True.
    """
    super(type(model_admin), model_admin).save_related(request, form, formsets, change)
    obj = form.instance
    # Enforce DEAL-02: Payment cleanup if closed unsuccessfully
    if 'closing_reason' in form.changed_data and not obj.active and obj.closing_reason:
        if not obj.closing_reason.success_reason:
            Payment.objects.filter(deal=obj).exclude(status=Payment.RECEIVED).delete()

    return True
