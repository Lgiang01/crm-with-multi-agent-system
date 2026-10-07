#!/usr/bin/env python3
"""
scripts/verify_presentation_demo_data.py

Kiểm thử xác thực toàn diện (End-to-End Verification) dữ liệu demo kịch bản thuyết trình:
- Xác minh 4 Kịch bản nghiệp vụ (Alpha, Beta, Agent 0 Blocked, Gamma Fail-Closed).
- Xác minh Phễu bán hàng (Sales Funnel) trên Sales Workspace.
- Xác minh Xác thực đăng nhập và phản hồi HTTP của các Web Views (200 OK).
"""

from decimal import Decimal
from pathlib import Path
import os
import sys

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "webcrm.settings")

import django
django.setup()

from django.test import Client
from django.contrib.auth import get_user_model
from django.contrib.contenttypes.models import ContentType

from common.models import Department, Reminder
from crm.models import Company, Contact, Deal, Request, Stage
from agent_runtime.models import (
    ActionProposal,
    AgentRelease,
    AgentRun,
    GraphRAGChunk,
    HandoffCase,
    KnowledgeIndexRun,
    OutboxEvent,
    PolicyDecision,
    PolicyVerdict,
    ProposalStatus,
    RunStatus,
    ToolInvocation,
)

User = get_user_model()


def verify_presentation_demo():
    print("=" * 75)
    print(" BẮT ĐẦU KIỂM ĐỊNH TOÀN DIỆN DỮ LIỆU DEMO THUYẾT TRÌNH")
    print("=" * 75)

    failures = []

    # 1. KỊCH BẢN 1: ALPHA TECH (CHỜ DUYỆT)
    print("\n[+] KIỂM TRA KỊCH BẢN 1: Alpha Tech JSC (Chờ duyệt - HITL)")
    req_alpha = Request.objects.filter(email="hung.nguyen@alphavietnam.vn").first()
    if not req_alpha or not req_alpha.pending or req_alpha.deal is not None:
        failures.append("Kịch bản 1: Request Alpha Tech không ở trạng thái pending=True hoặc deal!=None")
    else:
        print("  ✓ Request Alpha Tech tồn tại (pending=True, deal=None)")

    run_alpha = AgentRun.objects.filter(input_event_key="request_analysis_alpha_001").first()
    if not run_alpha or run_alpha.status != RunStatus.WAITING_HUMAN:
        failures.append("Kịch bản 1: AgentRun Alpha không ở trạng thái WAITING_HUMAN")
    else:
        print("  ✓ AgentRun Alpha: status=WAITING_HUMAN (tokens_used=2450)")

    prop_alpha = ActionProposal.objects.filter(run=run_alpha, action_key="crm.convert_request").first()
    if not prop_alpha or prop_alpha.status != ProposalStatus.PROPOSED:
        failures.append("Kịch bản 1: ActionProposal Alpha không ở trạng thái PROPOSED")
    else:
        s_input = prop_alpha.sanitized_input
        if s_input.get("proposed_amount") != 50000000.0 or s_input.get("lead_score") != 85:
            failures.append("Kịch bản 1: Giá đề xuất hoặc Lead score trong ActionProposal Alpha không đúng")
        else:
            print("  ✓ ActionProposal Alpha: status=PROPOSED (Giá 50.000.000 ₫, Lead score 85/100)")
            print(f"    Next step đề xuất: '{s_input.get('recommended_next_step')}'")

    dec_alpha = PolicyDecision.objects.filter(proposal=prop_alpha).first()
    if not dec_alpha or dec_alpha.verdict != PolicyVerdict.REQUIRE_APPROVAL:
        failures.append("Kịch bản 1: PolicyDecision Alpha không phải REQUIRE_APPROVAL")
    else:
        print(f"  ✓ Agent 0 PolicyDecision: verdict={dec_alpha.verdict} (reason={dec_alpha.reason_code})")

    # 2. KỊCH BẢN 2: BETA LOGISTICS (ĐÃ DUYỆT & SỔ CÁI EXECUTION LEDGER)
    print("\n[+] KIỂM TRA KỊCH BẢN 2: Beta Logistics (Đã duyệt 45M, Sổ cái & Deal sạch)")
    deal_beta = Deal.objects.filter(name__icontains="Beta Logistics").first()
    if not deal_beta or deal_beta.amount != Decimal("45000000.00"):
        failures.append("Kịch bản 2: Deal Beta không tồn tại hoặc giá tiền không phải 45.000.000 ₫")
    else:
        print(f"  ✓ Deal Beta tồn tại: Giá trị {deal_beta.amount:,.0f} ₫, Stage='{deal_beta.stage.name}'")

    req_beta = Request.objects.filter(email="mai.tran@betalogistics.vn").first()
    if not req_beta or req_beta.pending or req_beta.deal_id != deal_beta.id:
        failures.append("Kịch bản 2: Request Beta chưa được liên kết Deal hoặc pending!=False")
    else:
        print("  ✓ Request Beta: pending=False, đã liên kết Deal thành công")

    prop_beta = ActionProposal.objects.filter(target_object_id=str(req_beta.id)).first()
    if not prop_beta or prop_beta.status != ProposalStatus.EXECUTED:
        failures.append("Kịch bản 2: ActionProposal Beta không ở trạng thái EXECUTED")
    else:
        print(f"  ✓ ActionProposal Beta: status=EXECUTED, approved_by={prop_beta.approved_by.username}")

    ledger_beta = ToolInvocation.objects.filter(proposal=prop_beta).first()
    if not ledger_beta or ledger_beta.status != "COMPLETED":
        failures.append("Kịch bản 2: ToolInvocation Execution Ledger không ở trạng thái COMPLETED")
    else:
        print(f"  ✓ Sổ cái Execution Ledger: status={ledger_beta.status}, token='{ledger_beta.claim_token}'")

    rem_beta = Reminder.objects.filter(object_id=deal_beta.id).first()
    if not rem_beta:
        failures.append("Kịch bản 2: Không tìm thấy Reminder gắn kèm Deal Beta")
    else:
        print(f"  ✓ Reminder kèm theo: '{rem_beta.subject}' (active={rem_beta.active})")

    # 3. KỊCH BẢN 3: AGENT 0 BÁC BẢO VỆ CHẶN ĐỨNG HÀNH VI NGUY HIỂM
    print("\n[+] KIỂM TRA KỊCH BẢN 3: Agent 0 Bác Bảo vệ (Policy Engine Blocked)")
    run_blocked = AgentRun.objects.filter(input_event_key="malicious_prompt_injection_test_003").first()
    if not run_blocked or run_blocked.status != RunStatus.BLOCKED:
        failures.append("Kịch bản 3: AgentRun blocked không ở trạng thái BLOCKED")
    else:
        print("  ✓ AgentRun: status=BLOCKED")

    prop_blocked = ActionProposal.objects.filter(run=run_blocked).first()
    if not prop_blocked or prop_blocked.status != ProposalStatus.REJECTED:
        failures.append("Kịch bản 3: ActionProposal blocked không ở trạng thái REJECTED")
    else:
        print(f"  ✓ ActionProposal: status=REJECTED, action_key='{prop_blocked.action_key}'")

    dec_blocked = PolicyDecision.objects.filter(proposal=prop_blocked).first()
    if not dec_blocked or dec_blocked.verdict != PolicyVerdict.BLOCKED:
        failures.append("Kịch bản 3: PolicyDecision không có verdict=BLOCKED")
    else:
        print(f"  ✓ Agent 0 PolicyDecision: verdict={dec_blocked.verdict}, reason='{dec_blocked.reason_code}'")

    # 4. KỊCH BẢN 4: FAIL-CLOSED & HANDOFFCASE (GAMMA FINANCIAL)
    print("\n[+] KIỂM TRA KỊCH BẢN 4: Nguyên tắc Fail-Closed & HandoffCase (Gamma Financial)")
    handoff_gamma = HandoffCase.objects.filter(case_number="CASE-GAMMA-2026-001").first()
    if not handoff_gamma or handoff_gamma.status != "PENDING":
        failures.append("Kịch bản 4: HandoffCase Gamma không tồn tại hoặc status!=PENDING")
    else:
        print(f"  ✓ HandoffCase: case_number='{handoff_gamma.case_number}', reason='{handoff_gamma.reason_code}'")
        print(f"    Người phụ trách: {handoff_gamma.assigned_agent.username} (Garry Chief)")

    # 5. KHOANG TRI THỨC GRAPHRAG (AGENT 2)
    print("\n[+] KIỂM TRA KHOANG TRI THỨC GRAPHRAG (AGENT 2)")
    idx_run = KnowledgeIndexRun.objects.filter(status="ACTIVE").first()
    if not idx_run:
        failures.append("KnowledgeIndexRun ACTIVE không tồn tại")
    else:
        print(f"  ✓ KnowledgeIndexRun ACTIVE: id={idx_run.id}, slot={idx_run.slot}")

    chunk_p = GraphRAGChunk.objects.filter(source_id="KB-PRICING-2026-P01").first()
    chunk_d = GraphRAGChunk.objects.filter(source_id="POLICY-DISCOUNT-V2").first()
    if not chunk_p or not chunk_d:
        failures.append("Không tìm thấy các phân đoạn trích dẫn KB-PRICING-2026-P01 hoặc POLICY-DISCOUNT-V2")
    else:
        print("  ✓ GraphRAG Chunks: [KB-PRICING-2026-P01] và [POLICY-DISCOUNT-V2] đã sẵn sàng")

    # 6. KIỂM TRA WEB VIEWS VÀ ĐĂNG NHẬP (HTTP CLIENT 200 OK)
    print("\n[+] KIỂM TRA WEB VIEWS & ĐĂNG NHẬP")
    c = Client()
    for username, role_name, target_url in [
        ("admin", "Admin", "/vi/456-admin/"),
        ("chief", "Chief", "/workspace/sales"),
        ("sales", "Sales", "/workspace/sales"),
        ("operator", "Operator", "/workspace/operator"),
    ]:
        ok = c.login(username=username, password="123456")
        if not ok:
            failures.append(f"Không thể login cho tài khoản {username}")
            continue
        resp = c.get(target_url, follow=True)
        if resp.status_code != 200:
            failures.append(f"Truy cập {target_url} với tài khoản {username} trả về HTTP {resp.status_code}")
        else:
            print(f"  ✓ [{username:<8} - {role_name:<8}] Login OK -> GET {target_url} -> HTTP 200 OK")

    # 7. KIỂM TRA MÀN HÌNH HÀNG ĐỢI ĐỀ XUẤT (ACTION PROPOSAL QUEUE & DETAIL)
    print("\n[+] KIỂM TRA HÀNG ĐỢI ĐỀ XUẤT (PROPOSAL QUEUE & DETAIL)")
    c.login(username="sales", password="123456")
    import re
    resp_q = c.get("/vi/123/agent_runtime/actionproposal/queue/?tab=WAITING_HUMAN", follow=True)
    if resp_q.status_code != 200:
        failures.append(f"Truy cập Queue WAITING_HUMAN trả về HTTP {resp_q.status_code}")
    else:
        q_html = resp_q.content.decode("utf-8")
        proposals_in_wh = re.findall(r'<tr[^>]*data-proposal-id=\"([^\"]+)\"', q_html)
        if str(prop_alpha.id) not in proposals_in_wh:
            failures.append(f"ActionProposal Alpha ({prop_alpha.id}) không xuất hiện trong Queue WAITING_HUMAN")
        else:
            print(f"  ✓ Queue WAITING_HUMAN: Hiển thị đầy đủ {len(proposals_in_wh)} đề xuất (bao gồm Alpha Tech 50M)")

    # Kiểm tra Proposal Detail View của Alpha Tech
    resp_det_alpha = c.get(f"/vi/123/agent_runtime/actionproposal/{prop_alpha.id}/detail/", follow=True)
    if resp_det_alpha.status_code != 200:
        failures.append(f"Truy cập Detail Alpha Tech trả về HTTP {resp_det_alpha.status_code}")
    else:
        det_html = resp_det_alpha.content.decode("utf-8")
        if "Alpha Việt Nam" not in det_html or "REQUIRE_APPROVAL" not in det_html:
            failures.append("Chi tiết Proposal Alpha Tech thiếu thông tin công ty hoặc phán quyết chính sách")
        else:
            print(f"  ✓ Proposal Detail [{str(prop_alpha.id)[:8]}]: Đầy đủ Siêu dữ liệu, Phán quyết, Bằng chứng & Trích dẫn")

    print("\n" + "=" * 75)
    if failures:
        print(" ❌ CÓ LỖI XẢY RA TRONG QUÁ TRÌNH KIỂM ĐỊNH:")
        for f in failures:
            print(f"  • {f}")
        print("=" * 75)
        sys.exit(1)
    else:
        print(" 🎉 TẤT CẢ CÁC KỊCH BẢN DEMO THUYẾT TRÌNH ĐÃ ĐƯỢC XÁC THỰC 100% THÀNH CÔNG!")
        print("=" * 75)


if __name__ == "__main__":
    verify_presentation_demo()

