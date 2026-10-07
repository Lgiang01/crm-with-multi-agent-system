"""
Seed test data for Phase 10 Deal Cockpit E2E Browser Testing.
Sets up 3 Roles (Admin, Chief, Sales Rep), Stages, Deal with metadata, and proposals.
"""

import os
import django
from decimal import Decimal

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "webcrm.settings")
django.setup()

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.utils import timezone
from common.models import Department
from crm.models import Deal, Stage, Currency, ClosingReason, Company, Contact
from agent_runtime.models import ActionProposal, ProposalStatus, ProposalApproval, ApprovalRole, StageClassification

User = get_user_model()

def seed_demo_data():
    print("--- Seeding Phase 10 Demo Data ---")
    coworkers_group, _ = Group.objects.get_or_create(name='co-workers')
    chiefs_group, _ = Group.objects.get_or_create(name='chiefs')
    managers_group, _ = Group.objects.get_or_create(name='managers')
    operators_group, _ = Group.objects.get_or_create(name='operators')

    dept_sales, _ = Department.objects.get_or_create(name="Enterprise Sales Dept")
    dept_other, _ = Department.objects.get_or_create(name="Support Dept")

    # 1. Users
    admin_user, created = User.objects.get_or_create(
        username="admin",
        defaults={
            "email": "admin@example.com",
            "is_staff": True,
            "is_superuser": True,
            "first_name": "System",
            "last_name": "Admin"
        }
    )
    admin_user.set_password("adminpassword123")
    admin_user.is_staff = True
    admin_user.is_superuser = True
    admin_user.save()
    admin_user.groups.add(coworkers_group, dept_sales)

    chief_user, created = User.objects.get_or_create(
        username="garry_chief",
        defaults={
            "email": "chief@example.com",
            "is_staff": True,
            "first_name": "Garry",
            "last_name": "Chief"
        }
    )
    chief_user.set_password("chiefpassword123")
    chief_user.is_staff = True
    chief_user.save()
    chief_user.groups.add(coworkers_group, chiefs_group, managers_group, dept_sales)

    sales_user, created = User.objects.get_or_create(
        username="alice_sales",
        defaults={
            "email": "alice@example.com",
            "is_staff": True,
            "first_name": "Alice",
            "last_name": "Sales"
        }
    )
    sales_user.set_password("salespassword123")
    sales_user.is_staff = True
    sales_user.save()
    sales_user.groups.add(coworkers_group, managers_group, dept_sales)

    # 2. Currency
    currency, _ = Currency.objects.get_or_create(
        name="USD",
        defaults={
            "rate_to_state_currency": Decimal("1.0"),
            "rate_to_marketing_currency": Decimal("1.0"),
            "is_state_currency": True,
            "is_marketing_currency": True,
        }
    )

    # 3. Stages
    stage_discovery, _ = Stage.objects.get_or_create(
        name="Discovery",
        department=dept_sales,
        defaults={"index_number": 10, "default": True}
    )
    stage_proposal, _ = Stage.objects.get_or_create(
        name="Proposal Review",
        department=dept_sales,
        defaults={"index_number": 20}
    )
    stage_conditional, _ = Stage.objects.get_or_create(
        name="Won with Deposit",
        department=dept_sales,
        defaults={"index_number": 80, "conditional_success_stage": True}
    )
    stage_won, _ = Stage.objects.get_or_create(
        name="Closed Won",
        department=dept_sales,
        defaults={"index_number": 90, "success_stage": True}
    )

    # 4. Closing Reasons
    close_won, _ = ClosingReason.objects.get_or_create(
        name="Contract Executed",
        department=dept_sales,
        defaults={"success_reason": True, "index_number": 1}
    )
    close_lost, _ = ClosingReason.objects.get_or_create(
        name="Budget Cut",
        department=dept_sales,
        defaults={"success_reason": False, "index_number": 2}
    )

    # 5. Company & Contact
    company, _ = Company.objects.get_or_create(
        full_name="Fortune 500 Global Corp",
        defaults={
            "owner": sales_user,
            "department": dept_sales,
        }
    )
    contact, _ = Contact.objects.get_or_create(
        first_name="John",
        last_name="Doe",
        defaults={
            "email": "johndoe@globalcorp.com",
            "company": company,
            "owner": sales_user,
            "department": dept_sales,
        }
    )

    # 6. Deal 1: Primary Demo Deal
    deal1, _ = Deal.objects.get_or_create(
        id=101,
        defaults={
            "name": "Fortune 500 Cloud Migration",
            "ticket": "TKT-ENT-999",
            "amount": Decimal("250000.00"),
            "currency": currency,
            "stage": stage_discovery,
            "owner": sales_user,
            "department": dept_sales,
            "company": company,
            "contact": contact,
            "next_step": "Schedule Cloud Discovery Architecture Review",
            "next_step_date": timezone.now().date(),
            "workflow": "2026-10-01 - Created\n2026-10-05 - Completed Discovery",
            "active": True
        }
    )
    deal1.save()

    # Deal 2: Empty state deal
    deal2, _ = Deal.objects.get_or_create(
        id=102,
        defaults={
            "name": "New Inbound Lead Deal (Empty State)",
            "ticket": "TKT-EMPTY-001",
            "amount": Decimal("45000.00"),
            "currency": currency,
            "stage": stage_discovery,
            "owner": sales_user,
            "department": dept_sales,
            "next_step": "Pending initial outreach",
            "next_step_date": timezone.now().date(),
            "workflow": "",
            "active": True
        }
    )
    deal2.save()

    print(f"Demo data seeded successfully: Deal 101 ({deal1.name}), Deal 102 ({deal2.name}).")
    print(f"Users created: admin, garry_chief, alice_sales (all password: <role>password123)")

if __name__ == "__main__":
    seed_demo_data()

