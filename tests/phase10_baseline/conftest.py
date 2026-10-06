"""
Pytest configuration and baseline fixtures for Phase 10 Characterisation Suite.
Captures baseline state of Phase 09 prior to Phase 10 Deal Guidance changes.
"""

import os
import django
import pytest

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "webcrm.settings")
django.setup()

from decimal import Decimal
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.utils import timezone
from common.models import Department
from crm.models import (
    ClosingReason,
    Company,
    Contact,
    Currency,
    Deal,
    Payment,
    Stage,
)
from agent_runtime.models import (
    ActionProposal,
    AgentRun,
    ProposalStatus,
    RiskTier,
    RunStatus,
)

User = get_user_model()


@pytest.fixture
def baseline_department(db):
    """Standard Department for Phase 10 baseline fixtures."""
    dept, _ = Department.objects.get_or_create(name="Sales Dept Baseline P10")
    return dept


@pytest.fixture
def baseline_coworkers_group(db):
    group, _ = Group.objects.get_or_create(name="co-workers")
    return group


@pytest.fixture
def baseline_chiefs_group(db):
    group, _ = Group.objects.get_or_create(name="chiefs")
    return group


@pytest.fixture
def baseline_sales_user(db, baseline_department, baseline_coworkers_group):
    """Standard sales representative user."""
    user, _ = User.objects.get_or_create(
        username="sales_rep_p10_baseline",
        defaults={
            "email": "sales_p10@crm.local",
            "is_staff": True,
        },
    )
    user.groups.add(baseline_coworkers_group)
    user.groups.add(baseline_department)
    return user


@pytest.fixture
def baseline_chief_user(db, baseline_department, baseline_coworkers_group, baseline_chiefs_group):
    """Department chief user for approval workflows."""
    user, _ = User.objects.get_or_create(
        username="chief_p10_baseline",
        defaults={
            "email": "chief_p10@crm.local",
            "is_staff": True,
        },
    )
    user.groups.add(baseline_coworkers_group)
    user.groups.add(baseline_chiefs_group)
    user.groups.add(baseline_department)
    return user


@pytest.fixture
def baseline_admin_user(db):
    """Administrator / superoperator user."""
    user, _ = User.objects.get_or_create(
        username="admin_p10_baseline",
        defaults={
            "email": "admin_p10@crm.local",
            "is_staff": True,
            "is_superuser": True,
        },
    )
    return user


@pytest.fixture
def baseline_currency(db):
    """Default currency fixture."""
    currency, _ = Currency.objects.get_or_create(
        name="USD",
        defaults={
            "rate_to_state_currency": Decimal("1.0"),
            "rate_to_marketing_currency": Decimal("1.0"),
            "is_state_currency": True,
            "is_marketing_currency": True,
        },
    )
    return currency


@pytest.fixture
def baseline_stages(db, baseline_department):
    """Stages taxonomy for deal workflow."""
    default_stage, _ = Stage.objects.get_or_create(
        name="Lead P10",
        department=baseline_department,
        defaults={"default": True, "index_number": 10},
    )
    in_progress_stage, _ = Stage.objects.get_or_create(
        name="Negotiation P10",
        department=baseline_department,
        defaults={"default": False, "index_number": 50},
    )
    success_stage, _ = Stage.objects.get_or_create(
        name="Won P10",
        department=baseline_department,
        defaults={"default": False, "success_stage": True, "index_number": 90},
    )
    conditional_stage, _ = Stage.objects.get_or_create(
        name="Contract Signed P10",
        department=baseline_department,
        defaults={
            "default": False,
            "conditional_success_stage": True,
            "index_number": 80,
        },
    )
    return {
        "default": default_stage,
        "in_progress": in_progress_stage,
        "success": success_stage,
        "conditional": conditional_stage,
    }


@pytest.fixture
def baseline_closing_reasons(db, baseline_department):
    """Closing reasons for deal won/lost lifecycle."""
    won_reason, _ = ClosingReason.objects.get_or_create(
        name="Contract Finalized P10",
        department=baseline_department,
        defaults={"success_reason": True, "index_number": 1},
    )
    lost_reason, _ = ClosingReason.objects.get_or_create(
        name="Competitor Price P10",
        department=baseline_department,
        defaults={"success_reason": False, "index_number": 2},
    )
    return {
        "won": won_reason,
        "lost": lost_reason,
    }


@pytest.fixture
def baseline_company(db, baseline_sales_user, baseline_department):
    """Standard company fixture."""
    company, _ = Company.objects.get_or_create(
        full_name="Acme Corp P10 Baseline",
        defaults={
            "owner": baseline_sales_user,
            "department": baseline_department,
            "phone": "+1-555-0100",
        },
    )
    return company


@pytest.fixture
def baseline_contact(db, baseline_sales_user, baseline_department, baseline_company):
    """Standard contact fixture."""
    contact, _ = Contact.objects.get_or_create(
        email="contact_p10@acme.local",
        defaults={
            "first_name": "Bob",
            "last_name": "Miller",
            "company": baseline_company,
            "owner": baseline_sales_user,
            "department": baseline_department,
            "phone": "+1-555-0101",
        },
    )
    return contact


@pytest.fixture
def baseline_deal(
    db,
    baseline_sales_user,
    baseline_department,
    baseline_company,
    baseline_contact,
    baseline_currency,
    baseline_stages,
):
    """Standard Deal fixture."""
    deal, _ = Deal.objects.get_or_create(
        name="P10 Baseline Enterprise Deal",
        defaults={
            "owner": baseline_sales_user,
            "department": baseline_department,
            "company": baseline_company,
            "contact": baseline_contact,
            "currency": baseline_currency,
            "stage": baseline_stages["default"],
            "amount": Decimal("75000.00"),
            "next_step": "Initial demo meeting",
            "next_step_date": timezone.now().date(),
            "active": True,
        },
    )
    return deal


@pytest.fixture
def baseline_agent_run(db, baseline_sales_user, baseline_department):
    """Standard AgentRun fixture."""
    import hashlib
    import uuid
    run = AgentRun.objects.create(
        actor=baseline_sales_user,
        department=baseline_department,
        source_channel="test",
        idempotency_key_hash=hashlib.sha256(uuid.uuid4().bytes).hexdigest(),
        status=RunStatus.WAITING_HUMAN,
    )
    return run


@pytest.fixture
def baseline_action_proposal(db, baseline_agent_run, baseline_deal):
    """ActionProposal in Phase 09 baseline state (single approval)."""
    proposal = ActionProposal.objects.create(
        run=baseline_agent_run,
        tool_call_id="call_deal_step_p10_01",
        action_key="crm.update_deal_stage",
        risk_tier=RiskTier.MEDIUM,
        sanitized_input={"deal_id": baseline_deal.id, "target_stage_id": 2},
        status=ProposalStatus.PROPOSED,
        target=baseline_deal,
    )
    return proposal
