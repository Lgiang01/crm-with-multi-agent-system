"""
Fixtures and data factories for Phase 03 Baseline Characterisation Suite.
"""
from datetime import date, timedelta
from typing import List, Optional
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.utils.timezone import now

from common.models import Department, UserProfile
from crm.models import (
    ClosingReason,
    Company,
    Contact,
    Country,
    Currency,
    Deal,
    Lead,
    Product,
    Request,
    Stage,
)
from crm.services.dto import ActorContext
from tasks.models import Task, TaskStage

User = get_user_model()


def get_or_create_group(name: str) -> Group:
    group, _ = Group.objects.get_or_create(name=name)
    return group


def create_test_department(name: str = "Sales Department", currency: Optional[Currency] = None) -> Department:
    dept, _ = Department.objects.get_or_create(
        name=name,
        defaults={'default_currency': currency}
    )
    return dept


def create_test_currency(name: str = "USD", code: str = "USD", is_state: bool = True) -> Currency:
    curr, _ = Currency.objects.get_or_create(
        name=name[:3],
        defaults={'is_state_currency': is_state}
    )
    return curr


def ensure_default_groups():
    for name in ['co-workers', 'operators', 'managers', 'chiefs', 'superoperators']:
        Group.objects.get_or_create(name=name)


def create_test_user(
    username: str,
    group_names: Optional[List[str]] = None,
    is_superuser: bool = False,
    department: Optional[Department] = None,
) -> User:
    ensure_default_groups()
    user, created = User.objects.get_or_create(
        username=username,
        defaults={
            'email': f"{username}@example.com",
            'is_superuser': is_superuser,
            'is_staff': True,
        }
    )
    if created:
        user.set_password("pass123")
        user.save()

    if group_names:
        for g_name in group_names:
            group = get_or_create_group(g_name)
            user.groups.add(group)

    if department:
        user.groups.add(department)
        profile, _ = UserProfile.objects.get_or_create(user=user)
        profile.department = department
        profile.save()

    return user


def create_test_stage(
    department: Department,
    name: str = "Initial Contact",
    default: bool = True,
    success_stage: bool = False,
    index_number: int = 1,
) -> Stage:
    stage = Stage.objects.create(
        name=name,
        department=department,
        default=default,
        success_stage=success_stage,
        index_number=index_number,
    )
    return stage


def create_test_task_stage(
    name: str = "New",
    default: bool = True,
    in_progress: bool = False,
    done: bool = False,
    active: bool = True,
    index_number: int = 1,
) -> TaskStage:
    stage, _ = TaskStage.objects.get_or_create(
        name=name,
        defaults={
            'default': default,
            'in_progress': in_progress,
            'done': done,
            'active': active,
            'index_number': index_number,
        }
    )
    return stage


def create_test_closing_reason(
    name: str = "Contract Signed",
    department: Optional[Department] = None,
    success_reason: bool = True,
    index_number: int = 1,
) -> ClosingReason:
    if not department:
        department = create_test_department(name="Default Closing Dept")
    reason, _ = ClosingReason.objects.get_or_create(
        name=name,
        defaults={
            'department': department,
            'success_reason': success_reason,
            'index_number': index_number,
        }
    )
    return reason


def create_test_product(name: str = "Enterprise Cloud License") -> Product:
    prod, _ = Product.objects.get_or_create(name=name)
    return prod


def create_test_deal(
    name: str = "Test Deal",
    department: Optional[Department] = None,
    stage: Optional[Stage] = None,
    owner: Optional[User] = None,
    ticket: str = "DEAL-999",
    active: bool = True,
    next_step: str = "Follow up",
    next_step_date: Optional[date] = None,
) -> Deal:
    if not next_step_date:
        next_step_date = date.today() + timedelta(days=1)
    deal = Deal.objects.create(
        name=name,
        department=department,
        stage=stage,
        owner=owner,
        ticket=ticket,
        active=active,
        next_step=next_step,
        next_step_date=next_step_date,
    )
    return deal


def create_actor_context(user: User) -> ActorContext:
    return ActorContext.from_user(user)
