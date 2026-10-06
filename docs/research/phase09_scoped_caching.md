# Nghiên Cứu Bộ Nhớ Đệm Phân Vùng & Cơ Chế Vô Hiệu Hóa Tự Nhiên (Phase 09: Scoped Caching with Natural Invalidation)

> **Tài liệu tham chiếu chuẩn tắc (Canonical Technical Research Document)**  
> **Dự án:** Multi-AI Agent with CRM — Phase 09: Cited Sales Guidance  
> **Thành phần:** High-Performance Scoped Cache & Zero-Downtime Pointer Invalidation  
> **Trạng thái:** Đặc tả Kỹ thuật Chuẩn mực (Target Engineering Specification)

---

## 1. Bối Cảnh & Thách Thức Hiệu Năng

Trong các ứng dụng Sales Copilot, chi phí tài nguyên và độ trễ để xử lý một câu hỏi tra cứu chính sách là rất đáng kể:
1. **Truy vấn Vector HNSW + Graph Traversal**: Tốn $50 - 200\text{ ms}$ thời gian CPU/I/O cơ sở dữ liệu.
2. **Citation Revalidation Gate**: Tốn $20 - 50\text{ ms}$ để nạp model sống và tính toán SHA-256 hash.
3. **LangGraph Sidecar LLM Invocation**: Tốn $1000 - 3000\text{ ms}$ và tiêu hao token API.

Nếu nhiều nhân viên bán hàng cùng hỏi các câu hỏi tương tự nhau (ví dụ: *"Chính sách bảo hành cho gói Doanh nghiệp là gì?"*), việc gọi lại toàn bộ pipeline vừa gây chậm trễ trải nghiệm người dùng, vừa lãng phí chi phí. Tuy nhiên, việc áp dụng bộ nhớ đệm (Cache) thông thường tiềm ẩn rủi ro nghiêm trọng:
- **Rò rỉ phân quyền (ACL Leakage)**: Người dùng thuộc phòng ban A xem được câu trả lời được cache của phòng ban B.
- **Dữ liệu lỗi thời (Stale Cache)**: Khi chính sách mới được ban hành hoặc con trỏ tri thức (`KnowledgeActivePointer`) được xúc tiến (promoted), cache cũ vẫn trả về chính sách hết hạn.
- **Chi phí xóa cache (Cache Flush Overhead)**: Lệnh xóa toàn bộ cache (`cache.clear()`) sẽ làm sập hiệu năng hệ thống khi hàng loạt request rơi vào tình trạng Cache Stampede.

Phase 09 giải quyết triệt để thách thức này thông qua: **Scoped Caching kết hợp Natural Invalidation (Vô hiệu hóa tự nhiên qua CAS Pointer)**.

---

## 2. Công Thức Cấu Thành Khóa Bộ Nhớ Đệm (Cache Key Composition)

Dựa trên tài liệu Context7 về Django Cache Framework (`/django/django`):
Khóa cache phải là một chuỗi định danh tất định (deterministic string), phản ánh đầy đủ 4 chiều không gian cô lập:

$$\text{CacheKey} = \text{"guidance:"} + \text{actor\_scope} + \text{":"} + \text{query\_hash} + \text{":"} + \text{pointer\_token} + \text{":"} + \text{release\_version}$$

```mermaid
flowchart LR
    Prefix["Tiền tố:\n'guidance'"] --> Sep1[":"]
    Sep1 --> ActorScope["Actor Scope:\n(dept_id + group_hash)"]
    ActorScope --> Sep2[":"]
    Sep2 --> QueryHash["Query Hash:\nSHA-256(canonical_query)"]
    QueryHash --> Sep3[":"]
    Sep3 --> PointerToken["Pointer Token:\nKnowledgeActivePointer.version_token"]
    PointerToken --> Sep4[":"]
    Sep4 --> ReleaseVer["Release Version:\nActive AgentRelease.version"]
```

### Chi tiết các thành phần:
1. **`actor_scope` (Phạm vi Quyền hạn)**:
   - Được tính toán từ `ActorContext`:
     $$\text{actor\_scope} = \begin{cases} 
     \text{"global:super"} & \text{nếu là Superuser / Chief / Superoperator} \\
     \text{"dept:"} + \text{str(department\_id)} + \text{":g:"} + \text{hash(groups)} & \text{với nhân viên thông thường}
     \end{cases}$$
   - Đảm bảo nhân viên ở hai phòng ban khác nhau hoặc có tập nhóm quyền khác nhau **không bao giờ dùng chung một khóa cache**, triệt tiêu 100% rủi ro rò rỉ phân quyền.
2. **`query_hash` (Mã băm Câu hỏi Chuẩn hóa)**:
   - Câu hỏi được chuyển thành chữ thường, cắt khoảng trắng dư thừa và băm bằng SHA-256 (lấy 16 ký tự hex đầu tiên).
   - Ví dụ: `sha256("chính sách bảo hành doanh nghiệp")[:16]`.
3. **`pointer_token` (Con trỏ Tri thức Hoạt động)**:
   - Lấy trực tiếp từ trường `KnowledgeActivePointer.objects.get(scope='global').version_token`.
   - Đây là token ngẫu nhiên UUIDv4 được cập nhật nguyên tử (atomic) mỗi khi quản trị viên thực hiện Compare-And-Swap (CAS) xúc tiến một `KnowledgeIndexRun` mới.
4. **`release_version` (Phiên bản Phát hành của Agent)**:
   - Phiên bản hiện hành của Agent cấu hình trong hệ thống (ví dụ: `v1.2.0`).

---

## 3. Cơ Chế Vô Hiệu Hóa Tự Nhiên (Natural Cache Busting)

### 3.1 Không Cần Quét Xóa (Zero-Sweep Cache Bust)
Khi một chỉ mục tri thức mới được xúc tiến (Phase 07 CAS Promotion qua `KnowledgePromotionService`):
1. Bản ghi `KnowledgeActivePointer` cập nhật `active_run_id` mới và sinh ra một `version_token` hoàn toàn mới.
2. Toàn bộ các request tiếp theo tự động tính toán khóa cache mới có chứa `version_token` mới này.
3. **Kết quả**: Tất cả các khóa cache cũ lập tức bị bỏ rơi (naturally orphaned) và trở thành Cache Miss một cách tự nhiên mà **không cần chạy bất kỳ lệnh `cache.delete()` hay `cache.clear()` nào**.
4. Các khóa cũ sẽ tự động được giải phóng khỏi bộ nhớ Redis/Memcached khi hết hạn TTL.

### 3.2 Hạn Thời Gian Kép (Dual Expiration with 300s TTL)
- Mặc dù cơ chế Natural Invalidation xử lý hoàn hảo việc thay đổi toàn bộ index, vẫn có trường hợp một tài liệu đơn lẻ trong CRM bị sửa đổi khẩn cấp trước khi index mới được dựng.
- Do đó, mọi bản ghi cache đều được thiết lập thời gian sống cố định:
  $$\text{TTL} = 300\text{ giây (5 phút)}$$
- Khi kết hợp với tín hiệu Transactional Outbox (`knowledge.source_invalidated`), hệ thống đảm bảo thời gian phân kỳ tối đa giữa dữ liệu DB sống và cache không bao giờ vượt quá 300 giây.

---

## 4. Đặc Tả Hiện Thực Lớp Scoped Cache

```python
import hashlib
from typing import Any, Optional
from django.core.cache import cache
from agent_runtime.models.knowledge_index import KnowledgeActivePointer
from agent_runtime.policy.actor_context import ActorContext


class ScopedSalesGuidanceCache:
    """
    Quản lý bộ nhớ đệm phân vùng cho Sales Guidance.
    Đảm bảo an toàn phân quyền, triệt tiêu rò rỉ dữ liệu và tự động làm mới theo con trỏ tri thức.
    """
    DEFAULT_TTL_SECONDS = 300  # 5 phút

    @classmethod
    def compute_actor_scope(cls, actor: ActorContext) -> str:
        """Sinh chuỗi phạm vi quyền hạn dựa trên ActorContext."""
        if actor.is_superuser or actor.is_chief or actor.is_superoperator:
            return "scope:global_admin"
        
        dept_str = str(actor.department_id) if actor.department_id is not None else "none"
        sorted_groups = ",".join(sorted(list(actor.groups)))
        groups_hash = hashlib.sha256(sorted_groups.encode('utf-8')).hexdigest()[:8]
        return f"scope:dept_{dept_str}:grp_{groups_hash}"

    @classmethod
    def get_active_pointer_token(cls, scope: str = "global") -> str:
        """Lấy version_token nguyên tử của con trỏ tri thức hoạt động."""
        try:
            pointer = KnowledgeActivePointer.objects.only('version_token').get(scope=scope)
            return pointer.version_token
        except KnowledgeActivePointer.DoesNotExist:
            return "v0_unindexed"

    @classmethod
    def make_cache_key(
        cls, 
        actor: ActorContext, 
        query_text: str, 
        release_version: str = "1.0.0"
    ) -> str:
        """
        Tạo khóa cache chuẩn tắc 4 chiều.
        """
        actor_scope = cls.compute_actor_scope(actor)
        normalized_query = " ".join(query_text.strip().lower().split())
        query_hash = hashlib.sha256(normalized_query.encode('utf-8')).hexdigest()[:16]
        pointer_token = cls.get_active_pointer_token(scope="global")
        
        return f"guidance:{actor_scope}:{query_hash}:{pointer_token}:{release_version}"

    @classmethod
    def get(cls, key: str) -> Optional[Any]:
        """Truy xuất từ cache backend."""
        return cache.get(key)

    @classmethod
    def set(cls, key: str, value: Any, timeout: int = DEFAULT_TTL_SECONDS) -> None:
        """Lưu trữ vào cache backend kèm thời gian TTL."""
        cache.set(key, value, timeout=timeout)
```

---

## 5. Tích Hợp Tín Hiệu Vô Hiệu Hóa (Source Invalidation Signals)

Hệ thống tận dụng tín hiệu Outbox đã xây dựng ở Phase 07:
- [`agent_runtime/signals/knowledge_invalidation.py`](file:///home/nhattu/WorkSpace/MyProjects/Multi-ai-agent-with-CRM/multi-ai-agent-with-crm/agent_runtime/signals/knowledge_invalidation.py)
- Khi `help.Paragraph` hoặc `crm.Product` phát sinh `post_save`, `post_delete` hoặc `m2m_changed` (đổi phân quyền nhóm):
  - Tạo một `OutboxEvent` với `event_type = 'knowledge.source_invalidated'`.
  - Dispatcher nền ghi nhận sự kiện và lên lịch kích hoạt chu trình xây dựng lại chỉ mục (`build_knowledge_index`).
  - Khi chỉ mục mới hoàn tất và vượt qua Validation Gate, lệnh xúc tiến CAS Pointer sẽ đổi `pointer_token`, làm mới toàn bộ cache hệ thống một cách trơn tru.

---

## 6. Bảng Đối Chiếu Hiện Trạng Codebase

| Thành phần | Hiện trạng Codebase Phase 07/08 | Tích hợp trong Phase 09 |
| :--- | :--- | :--- |
| **KnowledgeActivePointer** | [`agent_runtime/models/knowledge_index.py#L94-L132`](file:///home/nhattu/WorkSpace/MyProjects/Multi-ai-agent-with-CRM/multi-ai-agent-with-crm/agent_runtime/models/knowledge_index.py#L94-L132) đã có `version_token` và `version` hỗ trợ CAS. | Sử dụng `pointer.version_token` trực tiếp trong chuỗi cache key của Sales Guidance. |
| **CAS Promotion Service** | [`agent_runtime/services/graphrag/promotion.py`](file:///home/nhattu/WorkSpace/MyProjects/Multi-ai-agent-with-CRM/multi-ai-agent-with-crm/agent_runtime/services/graphrag/promotion.py) cập nhật atomic pointer khi index run hoàn tất. | Ngay khi xúc tiến thành công, toàn bộ cache của Phase 09 tự động invalidate mà không cần thêm code hook. |
| **Invalidation Signals** | [`agent_runtime/signals/knowledge_invalidation.py`](file:///home/nhattu/WorkSpace/MyProjects/Multi-ai-agent-with-CRM/multi-ai-agent-with-crm/agent_runtime/signals/knowledge_invalidation.py) bắt `post_save`, `post_delete` của `Paragraph` và `Product`. | Kết hợp bảo chứng thời gian kép qua TTL 300s để bảo đảm tính tươi mới của dữ liệu. |
| **Service Layer Caching** | Chưa có lớp caching nào cho Sales Copilot. | Bổ sung `ScopedSalesGuidanceCache` vào `agent_runtime/services/sales_guidance.py`. |

---

## 7. Bảng Best Practices vs Anti-Patterns

| Tiêu chí | Best Practice (Chuẩn mực Phase 09) | Anti-Pattern (Lỗi cố hữu cần triệt tiêu) |
| :--- | :--- | :--- |
| **Cấu tạo khóa cache** | Ghép đủ 4 thành tố: `actor_scope`, `query_hash`, `pointer_token`, `release_version`. | Chỉ dùng `query_hash` thuần túy làm key (dẫn đến lộ dữ liệu chéo giữa các vai trò và phòng ban). |
| **Vô hiệu hóa cache** | Sử dụng Natural Invalidation thông qua `version_token` của con trỏ tri thức CAS. | Chạy lệnh `cache.clear()` toàn cục làm bay màu toàn bộ session và cache của các dịch vụ khác. |
| **Thời hạn TTL** | Đặt TTL ngắn hạn 300 giây kết hợp với cơ chế tái xác thực DB sống để triệt tiêu stale data. | Đặt `timeout=None` (vĩnh viễn) khiến nhân viên bán hàng tiếp tục nhận giá cũ ngay cả khi sản phẩm đã đổi giá. |
| **Xử lý Cache Stampede** | Khi cache miss, tính toán và lưu cache tuần tự; không để nhiều luồng cùng gọi Sidecar LLM cho một câu hỏi. | Cho phép hàng chục request đồng thời cùng gọi Sidecar khi cache hết hạn gây nghẽn kết nối và tốn token. |
