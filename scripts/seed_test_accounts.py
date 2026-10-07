#!/usr/bin/env python3
"""
scripts/seed_test_accounts.py

Tạo và lưu trữ các tài khoản kiểm thử chuẩn vào database (crm_db) với mật khẩu ngắn gọn:
- admin    / 123456 : Quản trị viên tối cao (Superuser + Staff, full control)
- chief    / 123456 : Trưởng phòng kinh doanh (Chief + Manager, Dual-Approval, Cockpit)
- sales    / 123456 : Nhân viên kinh doanh (Sales Rep + Manager, Deals/Leads, Sales Workspace)
- operator / 123456 : Kỹ thuật viên vận hành (Operator, Outbox/Runs/Kill Switch, Operator Workspace)
- guest    / 123456 : Khách nội bộ hạn chế (Co-worker, Read-only / Non-staff)

Đồng thời đồng bộ mật khẩu '123456' cho các tài khoản demo (garry_chief, alice_sales, IamSUPER, IamSALES).
"""

from pathlib import Path
import sys
import os

# Set up Django environment
REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "webcrm.settings")

import django
django.setup()

from django.contrib.auth import authenticate, get_user_model
from django.contrib.auth.models import Group
from common.models import Department, UserProfile

User = get_user_model()

DEFAULT_PASSWORD = "123456"

# Định nghĩa danh sách các tài khoản kiểm thử chuẩn
TEST_ACCOUNTS_CONFIG = [
    {
        "username": "admin",
        "password": DEFAULT_PASSWORD,
        "email": "admin@crm.local",
        "first_name": "Quản trị viên",
        "last_name": "Hệ thống",
        "is_staff": True,
        "is_superuser": True,
        "role_title": "Quản trị viên tối cao (System Admin / Superuser)",
        "groups": ["co-workers", "chiefs", "managers", "operators"],
        "departments": ["Enterprise Sales Dept", "Global sales"],
        "description": "Toàn quyền truy cập Django Admin, CRM Control Plane, tất cả Cockpits & Workspaces, cấu hình hệ thống.",
        "accessible_routes": [
            "/vi/456-admin/",
            "/vi/123/",
            "/workspace/sales",
            "/workspace/operator",
            "/proposals",
            "/cockpit/deals",
            "/cockpit/knowledge"
        ]
    },
    {
        "username": "chief",
        "password": DEFAULT_PASSWORD,
        "email": "chief@crm.local",
        "first_name": "Trưởng phòng",
        "last_name": "Kinh doanh",
        "is_staff": True,
        "is_superuser": False,
        "role_title": "Trưởng phòng kinh doanh / Quản lý cấp cao (Department Chief)",
        "groups": ["co-workers", "chiefs", "managers"],
        "departments": ["Enterprise Sales Dept", "Global sales"],
        "description": "Quyền phê duyệt cấp 2 (Dual-Approval), quản trị Thương vụ & Khách hàng tiềm năng toàn phòng ban, Governance & Deal Cockpit.",
        "accessible_routes": [
            "/vi/123/",
            "/workspace/sales",
            "/proposals",
            "/cockpit/deals"
        ]
    },
    {
        "username": "sales",
        "password": DEFAULT_PASSWORD,
        "email": "sales@crm.local",
        "first_name": "Chuyên viên",
        "last_name": "Kinh doanh",
        "is_staff": True,
        "is_superuser": False,
        "role_title": "Chuyên viên kinh doanh (Sales Representative)",
        "groups": ["co-workers", "managers"],
        "departments": ["Enterprise Sales Dept", "Global sales"],
        "description": "Quản lý Thương vụ (Deals), Khách hàng tiềm năng (Leads), Yêu cầu (Requests), tương tác AI Copilot trong Sales Workspace.",
        "accessible_routes": [
            "/vi/123/",
            "/workspace/sales"
        ]
    },
    {
        "username": "operator",
        "password": DEFAULT_PASSWORD,
        "email": "operator@crm.local",
        "first_name": "Kỹ thuật viên",
        "last_name": "Vận hành",
        "is_staff": True,
        "is_superuser": False,
        "role_title": "Kỹ thuật viên Vận hành Hệ thống (System Operator / DevOps)",
        "groups": ["co-workers", "operators"],
        "departments": ["Support Dept"],
        "description": "Giám sát hàng đợi Outbox Events, Lời gọi công cụ (Tool Invocations), Lượt chạy Agent (Agent Runs), kích hoạt Khóa ngắt khẩn cấp (Kill Switch).",
        "accessible_routes": [
            "/vi/123/",
            "/workspace/operator"
        ]
    },
    {
        "username": "guest",
        "password": DEFAULT_PASSWORD,
        "email": "guest@crm.local",
        "first_name": "Khách",
        "last_name": "Hạn chế",
        "is_staff": False,
        "is_superuser": False,
        "role_title": "Tài khoản Khách / Nội bộ hạn chế (Restricted Viewer / Guest)",
        "groups": ["co-workers"],
        "departments": [],
        "description": "Kiểm thử phân quyền RBAC mức tối thiểu. Đăng nhập được nhưng không có quyền quản trị, không vào được Admin.",
        "accessible_routes": [
            "/vi/123/ (chỉ xem hạn chế)"
        ]
    }
]

# Các tài khoản kiểm thử cũ cần cập nhật mật khẩu đồng bộ
LEGACY_ACCOUNTS = ["garry_chief", "alice_sales", "IamSUPER", "IamSALES", "test_operator", "admin_qa"]


def get_or_create_groups_and_depts():
    """Đảm bảo các Group và Department cốt lõi tồn tại."""
    groups = {}
    for gname in ["co-workers", "chiefs", "managers", "operators"]:
        grp, _ = Group.objects.get_or_create(name=gname)
        groups[gname] = grp

    depts = {}
    for dname in ["Enterprise Sales Dept", "Global sales", "Support Dept"]:
        dept, _ = Department.objects.get_or_create(name=dname)
        depts[dname] = dept

    return groups, depts


def seed_test_accounts():
    print("=" * 70)
    print(" BẮT ĐẦU ĐĂNG KÝ VÀ CẬP NHẬT TÀI KHOẢN TEST VÀO DATABASE")
    print("=" * 70)

    groups_map, depts_map = get_or_create_groups_and_depts()

    created_users = []

    for cfg in TEST_ACCOUNTS_CONFIG:
        username = cfg["username"]
        raw_pw = cfg["password"]

        user, created = User.objects.get_or_create(
            username=username,
            defaults={
                "email": cfg["email"],
                "first_name": cfg["first_name"],
                "last_name": cfg["last_name"],
                "is_staff": cfg["is_staff"],
                "is_superuser": cfg["is_superuser"],
            }
        )

        user.email = cfg["email"]
        user.first_name = cfg["first_name"]
        user.last_name = cfg["last_name"]
        user.is_staff = cfg["is_staff"]
        user.is_superuser = cfg["is_superuser"]
        user.set_password(raw_pw)
        user.save()

        # Cập nhật Groups
        target_groups = [groups_map[g] for g in cfg["groups"] if g in groups_map]
        for dept_name in cfg["departments"]:
            if dept_name in depts_map:
                target_groups.append(depts_map[dept_name])

        user.groups.set(target_groups)

        # Cập nhật Profile (ngôn ngữ mặc định tiếng Việt)
        profile, _ = UserProfile.objects.get_or_create(user=user)
        profile.language_code = "vi"
        profile.save(update_fields=["language_code"])

        # Kiểm chứng xác thực authenticate()
        auth_success = authenticate(username=username, password=raw_pw) is not None

        created_users.append({
            "cfg": cfg,
            "user": user,
            "created": created,
            "auth_success": auth_success
        })

    # Cập nhật mật khẩu cho các tài khoản legacy
    legacy_updated = []
    for leg_user in LEGACY_ACCOUNTS:
        try:
            u = User.objects.get(username=leg_user)
            u.set_password(DEFAULT_PASSWORD)
            u.save()
            profile, _ = UserProfile.objects.get_or_create(user=u)
            profile.language_code = "vi"
            profile.save(update_fields=["language_code"])
            auth_ok = authenticate(username=leg_user, password=DEFAULT_PASSWORD) is not None
            legacy_updated.append((leg_user, auth_ok))
        except User.DoesNotExist:
            pass

    # In kết quả báo cáo
    print(f"\n[+] ĐÃ LƯU THÀNH CÔNG {len(created_users)} TÀI KHOẢN KIỂM THỬ CHUẨN VÀO DATABASE:\n")
    for item in created_users:
        cfg = item["cfg"]
        u = item["user"]
        auth_str = "✅ AUTH PASS" if item["auth_success"] else "❌ AUTH FAILED"
        print(f" • Tên đăng nhập : {u.username:<10} | Mật khẩu: {cfg['password']:<8} | {auth_str}")
        print(f"   Vai trò       : {cfg['role_title']}")
        print(f"   Phân quyền    : is_superuser={u.is_superuser}, is_staff={u.is_staff}, groups={[g.name for g in u.groups.all()]}")
        print(f"   Mô tả         : {cfg['description']}")
        print(f"   Đường dẫn test: {', '.join(cfg['accessible_routes'])}")
        print("-" * 70)

    if legacy_updated:
        print(f"\n[+] ĐÃ ĐỒNG BỘ MẬT KHẨU '{DEFAULT_PASSWORD}' CHO CÁC TÀI KHOẢN PHỤ/CŨ:")
        for name, ok in legacy_updated:
            status = "✅ AUTH PASS" if ok else "❌ AUTH FAILED"
            print(f" • {name:<15} : {DEFAULT_PASSWORD} ({status})")
        print("-" * 70)

    all_verified = all(item["auth_success"] for item in created_users) and all(ok for _, ok in legacy_updated)
    if all_verified:
        print("\n🎉 TẤT CẢ TÀI KHOẢN ĐÃ ĐƯỢC XÁC THỰC THÀNH CÔNG VÀ LƯU VĨNH VIỄN TRONG DATABASE!\n")
    else:
        print("\n⚠️ CẢNH BÁO: CÓ TÀI KHOẢN CHƯA VƯỢT QUA XÁC THỰC AUTHENTICATE()!\n")
        sys.exit(1)


if __name__ == "__main__":
    seed_test_accounts()

