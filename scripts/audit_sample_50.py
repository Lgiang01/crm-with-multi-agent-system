
from pathlib import Path
import sys
import os

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
os.environ['DJANGO_SETTINGS_MODULE'] = 'webcrm.settings'
import django
django.setup()
from django.utils.translation import activate, gettext as _
activate('vi')

SAMPLE_50 = [
    # Core CRM
    ('Deal', 'Thương vụ'),
    ('Deals', 'Thương vụ'),
    ('Lead', 'Khách hàng tiềm năng'),
    ('Leads', 'Khách hàng tiềm năng'),
    ('Request', 'Yêu cầu'),
    ('Requests', 'Yêu cầu'),
    ('Contact person', 'Người liên hệ'),
    ('Company', 'Doanh nghiệp'),
    ('Closing reason', 'Lý do đóng thương vụ'),
    ('Lead Source', 'Nguồn khách hàng tiềm năng'),
    # Governance & Multi-Agent Runtime
    ('Action Proposal', 'Đề xuất hành động'),
    ('Action Proposals', 'Đề xuất hành động'),
    ('Agent Run', 'Lượt chạy Agent'),
    ('Outbox Event', 'Sự kiện Outbox'),
    ('Policy Decision', 'Quyết định chính sách'),
    ('Proposal Approval', 'Phê duyệt đề xuất'),
    ('GraphRAG Chunk', 'Phân đoạn GraphRAG'),
    ('Knowledge Index Run', 'Lượt chạy chỉ mục tri thức'),
    ('Tool Invocation', 'Lời gọi công cụ'),
    ('Handoff Case', 'Hồ sơ bàn giao'),
    # Workspace & Cockpit
    ('Workspace', 'Không gian làm việc'),
    ('Control Plane', 'Mặt phẳng điều khiển'),
    ('Governance Cockpit', 'Khoang quản trị'),
    ('Knowledge Cockpit', 'Khoang tri thức'),
    ('Deal Cockpit', 'Khoang thương vụ'),
    ('Staging Validation Gate', 'Cổng kiểm định tiền phát hành'),
    ('Kill Switch', 'Khóa ngắt khẩn cấp'),
    ('Dual-Approval', 'Phê duyệt kép'),
    ('Execution Ledger', 'Sổ cái thực thi'),
    ('Visual Diff Viewer', 'Khung so sánh biến động'),
    # UI Actions & Controls
    ('Save', 'Lưu'),
    ('Cancel', 'Hủy bỏ'),
    ('Submit', 'Gửi'),
    ('Approve', 'Phê duyệt'),
    ('Reject', 'Từ chối'),
    ('Edit', 'Chỉnh sửa'),
    ('Delete', 'Xóa'),
    ('Filter', 'Bộ lọc'),
    ('Apply', 'Áp dụng'),
    ('Clear', 'Xóa bộ lọc'),
    # States & Messages
    ('Stale Revision', 'Dữ liệu đã bị thay đổi'),
    ('Degraded Mode', 'Chế độ vận hành suy giảm'),
    ('Ambiguous State', 'Trạng thái chưa xác định'),
    ('Loading...', 'Đang tải...'),
    ('Close', 'Đóng'),
    ('Reconciliation', 'Đối soát'),
    ('Evidence', 'Bằng chứng'),
    ('Audit Trail', 'Nhật ký kiểm toán'),
    ('Dashboard', 'Bảng điều khiển'),
    ('Commercial proposal', 'Đề xuất thương mại'),
]

passed = 0
failed = 0
for en, expected_vi in SAMPLE_50:
    actual = _(en)
    if actual == expected_vi:
        passed += 1
    else:
        failed += 1
        print(f'MISMATCH: [{en}] Expected "{expected_vi}", got "{actual}"')

print(f'Audit Result: {passed}/50 PASSED (Failures: {failed})')
sys.exit(1 if failed else 0)
