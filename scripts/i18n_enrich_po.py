#!/usr/bin/env python3
"""
scripts/i18n_enrich_po.py

Enriches locale/vi/LC_MESSAGES/django.po with:
1. Approved glossary terms (Deal -> Thương vụ, Workspace -> Không gian làm việc, etc.)
2. Model verbose names and help texts for crm, agent_runtime, analytics, etc.
3. Django Admin action, filter, and column header translations.
4. Compiles binary django.mo using polib.
"""

from pathlib import Path
import polib

REPO_ROOT = Path(__file__).resolve().parent.parent
PO_PATH = REPO_ROOT / "locale" / "vi" / "LC_MESSAGES" / "django.po"
MO_PATH = REPO_ROOT / "locale" / "vi" / "LC_MESSAGES" / "django.mo"

# Comprehensive dictionary of approved glossary & UI terms
GLOSSARY_TRANSLATIONS = {
    # Core CRM Entities
    "Deal": "Thương vụ",
    "Deals": "Thương vụ",
    "Deal name": "Tên thương vụ",
    "Deal Summary": "Tóm tắt Thương vụ",
    "Deal Summary for last 365 days": "Tóm tắt thương vụ trong 365 ngày qua",
    "Total deals": "Tổng số thương vụ",
    "Total closed deals": "Tổng số thương vụ đã đóng",
    "Closing reason": "Lý do đóng thương vụ",
    "Closing reasons": "Lý do đóng thương vụ",
    "Closing reason Summary": "Tổng hợp lý do đóng thương vụ",
    "Closing reason over month": "Lý do đóng thương vụ theo tháng",
    "Lead": "Khách hàng tiềm năng",
    "Leads": "Khách hàng tiềm năng",
    "Lead Source": "Nguồn khách hàng tiềm năng",
    "Lead Sources": "Nguồn khách hàng tiềm năng",
    "Commercial proposal": "Đề xuất thương mại",
    "Commercial proposals": "Đề xuất thương mại",
    "price proposal": "Đề xuất giá",
    "Price Offer": "Báo giá",
    "Request": "Yêu cầu",
    "Requests": "Yêu cầu",
    "Contact person": "Người liên hệ",
    "Contact persons": "Người liên hệ",
    "Company": "Doanh nghiệp",
    "Companies": "Doanh nghiệp",
    "Product": "Sản phẩm",
    "Products": "Sản phẩm",
    "Product category": "Danh mục sản phẩm",
    "Product categories": "Danh mục sản phẩm",
    "Output": "Đơn hàng xuất",
    "Outputs": "Đơn hàng xuất",
    "Shipment": "Giao hàng",
    "Shipments": "Giao hàng",
    "Currency": "Loại tiền tệ",
    "Currencies": "Loại tiền tệ",
    "Currency rate": "Tỷ giá tiền tệ",
    "Currency rates": "Tỷ giá tiền tệ",
    "Payment": "Đợt thanh toán",
    "Payments": "Đợt thanh toán",
    "Tag": "Thẻ nhãn",
    "Tags": "Thẻ nhãn",
    "Type of Clients": "Loại khách hàng",
    "Types of Clients": "Loại khách hàng",
    "Industry of Clients": "Ngành nghề khách hàng",
    "Industries of Clients": "Ngành nghề khách hàng",

    # Workspace & Cockpits
    "Workspace": "Không gian làm việc",
    "Workspaces": "Không gian làm việc",
    "Control Plane": "Mặt phẳng điều khiển",
    "Governance Cockpit": "Khoang quản trị",
    "Knowledge Cockpit": "Khoang tri thức",
    "Deal Cockpit": "Khoang thương vụ",
    "Dashboard": "Bảng điều khiển",
    "Dashboards": "Bảng điều khiển",

    # Multi-Agent Runtime Core Models
    "Agent Runtime": "Môi trường thực thi Agent",
    "Action Proposal": "Đề xuất hành động",
    "Action Proposals": "Đề xuất hành động",
    "Agent Release": "Bản phát hành Agent",
    "Agent Releases": "Bản phát hành Agent",
    "Agent Run": "Lượt chạy Agent",
    "Agent Runs": "Lượt chạy Agent",
    "BFF Session Binding": "Liên kết phiên BFF",
    "BFF Session Bindings": "Liên kết phiên BFF",
    "GraphRAG Chunk": "Phân đoạn GraphRAG",
    "GraphRAG Chunks": "Phân đoạn GraphRAG",
    "GraphRAG Entity": "Thực thể GraphRAG",
    "GraphRAG Entities": "Thực thể GraphRAG",
    "GraphRAG Relation": "Quan hệ GraphRAG",
    "GraphRAG Relations": "Quan hệ GraphRAG",
    "Handoff Case": "Hồ sơ bàn giao",
    "Handoff Cases": "Hồ sơ bàn giao",
    "Knowledge Index Run": "Lượt chạy chỉ mục tri thức",
    "Knowledge Index Runs": "Lượt chạy chỉ mục tri thức",
    "Knowledge Active Pointer": "Con trỏ tri thức hiệu lực",
    "Knowledge Active Pointers": "Con trỏ tri thức hiệu lực",
    "Outbox Event": "Sự kiện Outbox",
    "Outbox Events": "Sự kiện Outbox",
    "Policy Decision": "Quyết định chính sách",
    "Policy Decisions": "Quyết định chính sách",
    "Proposal Approval": "Phê duyệt đề xuất",
    "Proposal Approvals": "Phê duyệt đề xuất",
    "Tool Invocation": "Lời gọi công cụ",
    "Tool Invocations": "Lời gọi công cụ",

    # Admin Column Headers & Fields
    "Proposal ID": "Mã Đề xuất",
    "Run ID": "Mã Lượt chạy",
    "Decision ID": "Mã Quyết định",
    "Invocation ID": "Mã Lời gọi",
    "Event ID": "Mã Sự kiện",
    "Release ID": "Mã Bản phát hành",
    "Case ID": "Mã Hồ sơ",
    "Case Number": "Số hồ sơ",
    "Index Run ID": "Mã Lượt chỉ mục",
    "Binding ID": "Mã Liên kết",
    "Entity ID": "Mã Thực thể",
    "Relation ID": "Mã Quan hệ",
    "Reason Code": "Mã lý do",
    "Verdict": "Phán quyết",
    "Risk Tier": "Mức độ rủi ro",
    "Status": "Trạng thái",
    "Actor": "Tác tử / Người thực hiện",
    "Revision": "Phiên bản sửa đổi",
    "Proposals": "Đề xuất",
    "Command Name": "Tên lệnh",
    "Result Hash": "Mã băm kết quả",
    "Payload Hash": "Mã băm dữ liệu",
    "Business Key": "Khóa nghiệp vụ",
    "Event Type": "Loại sự kiện",
    "Schema Version": "Phiên bản cấu trúc",
    "Producer": "Nguồn phát sinh",
    "Payload": "Dữ liệu tải tin",
    "Redaction Class": "Phân loại che giấu dữ liệu",
    "Lease Token": "Mã giữ chỗ (Lease)",
    "Lease Expires At": "Thời hạn giữ chỗ",
    "Retry Count": "Số lần thử lại",
    "Available At": "Thời điểm khả dụng",
    "Processed At": "Thời điểm xử lý",
    "Error Log": "Nhật ký lỗi",
    "Slot": "Ngăn Blue/Green",
    "Scope": "Phạm vi",
    "Distance Metric": "Độ đo khoảng cách",
    "Source Manifest": "Bản kê khai nguồn",
    "Validation Evidence": "Bằng chứng kiểm định",
    "Completed At": "Thời điểm hoàn tất",
    "Created At": "Thời điểm tạo",
    "Resolved At": "Thời điểm giải quyết",
    "Activated At": "Thời điểm kích hoạt",
    "Updated At": "Thời điểm cập nhật",
    "Version Token": "Mã phiên bản",
    "Sequential Version": "Số thứ tự phiên bản",
    "Token Hash (SHA-256)": "Mã băm Token (SHA-256)",
    "Issuer": "Đơn vị phát hành",
    "Audience": "Đối tượng nhận",
    "Authorized Party": "Bên được ủy quyền",
    "Session Version": "Phiên bản phiên làm việc",
    "Anti-Replay Nonce": "Mã chống phát lại (Nonce)",
    "Revocation Generation": "Thế hệ thu hồi",
    "Expires At": "Thời hạn hết hiệu lực",
    "Is Revoked": "Đã bị thu hồi",
    "Revoked At": "Thời điểm thu hồi",
    "Canonical Slug": "Định danh chuẩn hóa",
    "Entity Type": "Loại thực thể",
    "Source Entity": "Thực thể nguồn",
    "Target Entity": "Thực thể đích",
    "Relation Type": "Loại quan hệ",
    "Weight": "Trọng số",
    "Confidence": "Độ tin cậy",
    "Evidence Chunks": "Các phân đoạn bằng chứng",
    "Is Public": "Công khai",
    "Is Draft": "Bản nháp",
    "Is Unverified": "Chưa kiểm định",
    "Prompt Hash": "Mã băm lời nhắc",
    "Provider Hash": "Mã băm nhà cung cấp",
    "Tool Hash": "Mã băm công cụ",
    "Policy Hash": "Mã băm chính sách",
    "Allowed Capabilities": "Năng lực cho phép",
    "Egress Allowlist": "Danh sách trắng kết nối ra ngoài",
    "Release Name": "Tên bản phát hành",
    "Version": "Phiên bản",
    "Is Active": "Đang hoạt động",
    "Next step": "Bước tiếp theo",
    "Step date": "Ngày thực hiện bước tiếp theo",
    "Workflow": "Quy trình",
    "Stage": "Giai đoạn",
    "Stages": "Giai đoạn",
    "Stages dates": "Lịch sử giai đoạn",
    "Probability (%)": "Xác suất (%)",
    "Describe briefly what needs to be done in the next step.": "Mô tả ngắn gọn công việc cần làm ở bước tiếp theo.",
    "Date to which the next step should be taken.": "Ngày cần hoàn thành bước tiếp theo.",
    "Co-owner": "Người đồng phụ trách",
    "Remind me.": "Nhắc nhở tôi.",
    "Relevant": "Phù hợp",
    "Important": "Quan trọng",
    "City": "Thành phố",
    "Country": "Quốc gia",
    "country": "quốc gia",
    "Contact": "Người liên hệ",
    "Summary": "Tóm tắt",
    "Assigned Agent": "Agent phụ trách",
    "Channel": "Kênh tiếp nhận",

    # Architecture, Governance & Verification Terms
    "Reconciliation": "Đối soát",
    "Evidence": "Bằng chứng",
    "Audit Trail": "Nhật ký kiểm toán",
    "Execution Ledger": "Sổ cái thực thi",
    "Kill Switch": "Khóa ngắt khẩn cấp",
    "Dual-Approval": "Phê duyệt kép",
    "Human-in-the-Loop": "Con người giám sát và can thiệp",
    "Visual Diff Viewer": "Khung so sánh biến động",
    "Staging Validation Gate": "Cổng kiểm định tiền phát hành",
    "Promote selected run to ACTIVE (CAS)": "Thăng cấp lượt chạy đã chọn sang ACTIVE (CAS)",
    "Run Staging Validation Gate": "Chạy kiểm định tiền phát hành (Staging Gate)",
    "Rollback active pointer to this run": "Hoàn nguyên con trỏ hiệu lực về lượt chạy này",
    "Promote to Active": "Thăng cấp sang phân vùng hiệu lực",
    "Run Validation Gate": "Chạy kiểm định tiền phát hành",
    "Rollback to Run": "Hoàn nguyên về lượt chạy này",
    "Stale Revision": "Dữ liệu đã bị thay đổi",
    "Degraded Mode": "Chế độ vận hành suy giảm",
    "Ambiguous State": "Trạng thái chưa xác định",
    "Chunks": "Phân đoạn",
    "Entities": "Thực thể",
    "Relations": "Quan hệ",
    "Active Run": "Lượt chạy hiệu lực",
    "Chunk ID": "Mã Phân đoạn",

    # UI Generic Controls
    "Save": "Lưu",
    "Save and continue editing": "Lưu và tiếp tục chỉnh sửa",
    "Save and add another": "Lưu và thêm mới",
    "Cancel": "Hủy bỏ",
    "Submit": "Gửi",
    "Approve": "Phê duyệt",
    "Reject": "Từ chối",
    "Delete": "Xóa",
    "Edit": "Chỉnh sửa",
    "View": "Xem",
    "Filter": "Bộ lọc",
    "Search": "Tìm kiếm",
    "Apply": "Áp dụng",
    "Clear": "Xóa bộ lọc",
    "Close": "Đóng",
    "Loading...": "Đang tải...",
    "Select": "Chọn",
    "Select all": "Chọn tất cả",
    "Actions": "Thao tác",
}


def main():
    print(f"Loading {PO_PATH}...")
    po = polib.pofile(str(PO_PATH), encoding="utf-8")
    original_count = len(po)

    # 1. Systematic correction of "giao dịch" to "thương vụ" for deal phrases
    updated_phrases = 0
    for entry in po:
        if "deal" in entry.msgid.lower():
            old_str = entry.msgstr
            new_str = old_str.replace("Giao dịch", "Thương vụ").replace("giao dịch", "thương vụ")
            if new_str != old_str:
                entry.msgstr = new_str
                updated_phrases += 1

    # 2. Add or update all glossary translations
    added_count = 0
    updated_glossary = 0
    for msgid, msgstr in GLOSSARY_TRANSLATIONS.items():
        existing = po.find(msgid)
        if existing:
            if existing.msgstr != msgstr:
                existing.msgstr = msgstr
                updated_glossary += 1
        else:
            new_entry = polib.POEntry(
                msgid=msgid,
                msgstr=msgstr,
                occurrences=[("glossary_approved", "1")]
            )
            po.append(new_entry)
            added_count += 1

    # Save PO file
    po.save(str(PO_PATH))
    print(f"Updated {updated_phrases} deal/giao dịch phrases.")
    print(f"Updated {updated_glossary} existing glossary entries.")
    print(f"Added {added_count} new entries. Total entries now: {len(po)} (was {original_count}).")

    # Compile MO file
    po.save_as_mofile(str(MO_PATH))
    print(f"Successfully compiled binary MO file to {MO_PATH}!")


if __name__ == "__main__":
    main()
