import pytest
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from common.models import Department
from crm.models import Company, Contact, Lead, Request

User = get_user_model()


@pytest.fixture
def baseline_department(db):
    Group.objects.get_or_create(name="co-workers")
    dept, _ = Department.objects.get_or_create(id=1, defaults={"name": "Sales Ops"})
    return dept


@pytest.fixture
def baseline_operator(db, baseline_department):
    Group.objects.get_or_create(name="co-workers")
    user, _ = User.objects.get_or_create(
        username="operator_baseline",
        defaults={
            "email": "operator@crm.local",
            "is_staff": True,
        },
    )
    user.groups.add(baseline_department)
    return user


@pytest.fixture
def baseline_company(db, baseline_operator, baseline_department):
    comp, _ = Company.objects.get_or_create(
        full_name="Acme Corporation",
        defaults={
            "owner": baseline_operator,
            "department": baseline_department,
            "phone": "+1-555-0100",
        },
    )
    return comp


@pytest.fixture
def baseline_contact(db, baseline_operator, baseline_department, baseline_company):
    contact, _ = Contact.objects.get_or_create(
        email="john.doe@acme.com",
        defaults={
            "first_name": "John",
            "last_name": "Doe",
            "phone": "+1-555-0199",
            "owner": baseline_operator,
            "department": baseline_department,
            "company": baseline_company,
        },
    )
    return contact


@pytest.fixture
def baseline_lead(db, baseline_operator, baseline_department):
    lead, _ = Lead.objects.get_or_create(
        email="jane.lead@example.com",
        defaults={
            "first_name": "Jane",
            "last_name": "Prospect",
            "phone": "+1-555-0288",
            "owner": baseline_operator,
            "department": baseline_department,
        },
    )
    return lead

