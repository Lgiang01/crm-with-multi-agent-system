# Đặc tả nâng cấp Django CRM thành Multi-Agent Platform

> **LƯU Ý**: Tài liệu gốc. Xin vui lòng tham khảo bản quy hoạch tổng thể mới nhất tại [ai_adoption_roadmap.md](roadmap/ai_adoption_roadmap.md) bao gồm lộ trình 4 giai đoạn, kiến trúc 4 trụ cột và checklist chuẩn hóa.

## Trạng thái và phạm vi

**TARGET architecture — chưa triển khai.** Tài liệu là kim chỉ nam thiết kế sau audit source CRM và RecSys-MLops. Không được diễn giải các model, API, sidecar, migration, SLO hay tool dưới đây là capability hiện hữu trước khi có code, migration, test và deploy evidence.

## 1. AS-IS đã xác minh

| Mảng | Sự thật hiện hữu | Source |
| --- | --- | --- |
| Web/runtime | Django MVT và Django Admin; WSGI | `webcrm/urls.py:14`, `webcrm/settings.py:155` |
| Database | SQLite mặc định; MySQL/PostgreSQL chỉ là options comment | `webcrm/settings.py:27` |
| CRM mutation | Request/contact/lead flow nằm trong `RequestAdmin`; Deal transition/close nằm trong `DealAdmin` | `crm/site/requestadmin.py:256`, `crm/site/dealadmin.py:419` |
| Permissions | Chief/superoperator/superuser global; operator theo department; owner/co-owner scope | `crm/utils/clarify_permission.py:6` |
| Knowledge source | `Paragraph` có groups, language, draft, verification flags; Product thuộc CRM scope | `help/models.py:89`, `crm/models/product.py:29` |
| Tasks | Active subtask chặn parent close; completed subtasks có thể auto-close parent | `tasks/models/task.py:53`, `tasks/models/task.py:78` |
| Massmail | Sender thread, daily limits, random pause 15–35s; unsubscribe đặt `MassContact.massmail` và recipient `massmail` false | `massmail/utils/sendmassmail.py:82`, `massmail/views/unsubscribes.py:7` |
| VoIP | Zadarma webhook xác thực signature/IP, xử lý call-end, bỏ qua `NOTIFY_RECORD` | `voip/views/voipwebhook.py:22` |

## 2. Bài học từ RecSys-MLops

Tiếp thu kỷ luật kỹ thuật, không sao chép nguyên xi nền tảng hạ tầng:

- Hợp đồng công cụ có phiên bản (versioned tool contracts), xác thực DTO nghiêm ngặt, bản chụp bằng chứng bất biến (immutable evidence snapshots).
- Tính lũy nghiệm (idempotency), máy trạng thái đóng an toàn (fail-closed state machine), trạng thái `NEEDS_ATTENTION` rõ ràng cho các tác vụ có hiệu ứng mơ hồ.
- Manifest cho chỉ mục tri thức, thẩm định staging đa tầng, lưu trữ bằng chứng thăng cấp/rollback.
- Tách biệt quyết định release khỏi việc thay đổi hạ tầng triển khai.

**Không** đưa các control plane phức tạp như Kafka/Flink/Spark/Feast/Kubeflow/KServe/A2A/KEDA/Istio/Jenkins vào giai đoạn ưu tiên máy ảo đơn (VM-first). RecSys-MLops là tài liệu tham khảo triển khai có giá trị, không phải bằng chứng cho thấy toàn bộ tech stack của nó là cần thiết hoặc đã được kiểm chứng trên production cho CRM.

## 3. Quyết định kiến trúc (Architecture decision)

### 3.1 Tô-pô mục tiêu (Target topology)

```text
[Django CRM control plane]
danh tính + phân quyền hiện hữu
AgentRun / ActionProposal / PolicyDecision / ToolInvocation
ranh giới Django domain service + outbox + kiểm toán (audit)
             ↕ hợp đồng có phiên bản, đã xác thực (authenticated, versioned contracts)
[LLM sidecar]
runtime LangGraph + adapter nhà cung cấp Gemini
context chỉ đọc + đề xuất có cấu trúc + không ORM/không truy cập trực tiếp CRM DB
```

### 3.2 Quy tắc sở hữu (Ownership rules)

| Chủ thể (Owner) | Bắt buộc sở hữu | Tuyệt đối không sở hữu |
| --- | --- | --- |
| Django CRM | Tác nhân đã xác thực, quyền hạn bản ghi, trạng thái nghiệp vụ, chính sách, phê duyệt, tính lũy nghiệm, kiểm toán, thao tác ghi thực tế | Vòng lặp suy luận LLM (reasoning loop) |
| LLM sidecar | Định hình context, gọi Gemini, đề xuất hợp lệ schema, checkpoint thực thi | Database CRM, ORM, ModelAdmin, thay đổi dữ liệu bên ngoài |
| Gemini | Suy luận, trích xuất, phân loại, soạn thảo văn bản, đề xuất công cụ | Cấp quyền, phê duyệt chính sách, ghi dữ liệu CRM, chân lý kiểm toán |

### 3.3 Hợp đồng Sidecar (Sidecar contract)

Mỗi request gửi sang sidecar bao gồm `run_id`, `thread_id` do server tạo, phạm vi năng lực tác nhân, phiên bản tool registry, context chỉ đọc đã làm sạch, và thời hạn xử lý (deadline). Sidecar trả về đề xuất có cấu trúc hoặc kết quả đọc. Django từ chối các trường không xác định, phiên bản hợp đồng lỗi thời, tên tool bị cấm, và bất kỳ đề xuất nào có bản ghi đích không thể phân quyền ở phía server.

Sidecar không nắm giữ thông tin xác thực database cho CRM. Nếu sử dụng tính năng lưu checkpoint bền vững của LangGraph, sidecar nhận một kho lưu trữ/database trạng thái thực thi độc lập với user có đặc quyền tối thiểu. `thread_id` luôn bằng UUID bất biến của `AgentRun`. Checkpoint chỉ phục vụ khôi phục thực thi; các bản ghi Django luôn là nguồn chân lý nghiệp vụ.

### 3.4 Ranh giới triển khai LangGraph (LangGraph implementation boundary)

Giai đoạn I sử dụng một `StateGraph` phẳng duy nhất, chỉ điều hướng dựa trên danh sách trắng năng lực (capability allowlist) do Django cung cấp: Agent 2 trả về tri thức có căn cứ, Agent 3 trả về đề xuất vận hành, và Agent 4 trả về bản nháp bán hàng chỉ đọc. Chính sách của Agent 0 và tiếp nhận/quản lý run của Agent 1 vẫn là các service tiền định của Django nằm ngoài graph. Không sử dụng supervisor/swarm, agent tự chuyển tiếp việc (self-selected handoff), hay graph node tự thực thi công cụ CRM.

Một đề xuất phải được lưu bền vững và kiểm tra chính sách bởi Django trước khi kích hoạt ngắt phê duyệt (approval interrupt). Endpoint tiếp tục (resume) xác nhận quyền sở hữu nguyên tử và thực thi đề xuất thông qua domain service, lưu kết quả cuối cùng bền vững, sau đó tiếp tục graph chỉ để render kết quả bền vững đó. `interrupt()` không được đặt sau một tác dụng phụ (side effect) vì node sẽ chạy lại khi resume.

## 4. Các bản ghi control-plane mục tiêu (Target control-plane records)

Tất cả các bản ghi dưới đây là các Django model **MỤC TIÊU (TARGET)**; hiện chưa có model nào tồn tại trong mã nguồn.

| Bản ghi | Mục đích | Bất biến bắt buộc |
| --- | --- | --- |
| `AgentRun` | Vòng đời nghiệp vụ bền vững | Run ID do server tạo, tác nhân, trạng thái, bản release, phạm vi lũy nghiệm |
| `ActionProposal` | Một hành động tool đề xuất | `tool_call_id` bất biến, hash đầu vào, ID bằng chứng, trạng thái phê duyệt |
| `PolicyDecision` | Phán quyết tiền định | Phạm vi trích xuất từ tác nhân đã xác thực, phiên bản registry, lý do, dấu thời gian |
| `ToolInvocation` | Sổ cái thực thi | Khóa duy nhất `(run_id, tool_call_id)`, hash kết quả, ID tương quan bên ngoài |
| `HandoffCase` | Hàng đợi kiểm soát con người | Hội thoại kênh, người được phân công, kiểm toán chuyển đổi trạng thái |
| `AgentRelease` | Bản chụp phiên bản | Phiên bản prompt / provider / tool / policy / index |
| `KnowledgeIndexRun` | Vòng đời chỉ mục | Manifest nguồn, model / số chiều, bằng chứng thẩm định, phiên bản con trỏ active |

### 4.1 Vòng đời (Lifecycle)

```text
RECEIVED → ROUTED → PROPOSED → POLICY_CHECKED
       → WAITING_HUMAN → CLAIMED → EXECUTING → COMPLETED
                               ↘ NEEDS_ATTENTION
POLICY_CHECKED → BLOCKED | CANCELLED
```

Endpoint tiếp tục (resume) trích xuất tác nhân từ request đã xác thực, nạp đề xuất theo run ID thuộc đường dẫn, kiểm tra thẩm quyền của người duyệt, và xác nhận quyền sở hữu nguyên tử cho đúng một đề xuất chưa được xử lý. Endpoint tuyệt đối không chấp nhận `user_id`, phòng ban, run ID, số tiền rủi ro, model đích, hay thẩm quyền từ các trường trong body. Các yêu cầu phát lại (replay) trả về kết quả đã lưu. Timeout không rõ ràng sau khi ghi dữ liệu sẽ chuyển thành trạng thái `NEEDS_ATTENTION`; cấm thử lại mù quáng (no blind retry).

## 5. Mô hình chính sách (Policy model)

Chính sách là code Python tiền định, được hỗ trợ bởi một registry công cụ tĩnh. Không để LLM này đi phê duyệt LLM khác.

| Kiểm tra | Nguồn phía Server | Xử lý khi thất bại |
| --- | --- | --- |
| Danh tính và phân quyền | Request đã xác thực + service phân quyền hiện hữu + query bản ghi có phạm vi | `BLOCKED` |
| Tool / Phiên bản | Registry hiện tại và bản chụp release | `BLOCKED` |
| Bản ghi đích / Quyền sở hữu | Bản ghi đích được nạp ở server, không lấy từ payload client | `BLOCKED` |
| Bằng chứng (Evidence) | ID nguồn / phiên bản bất biến, bắt buộc theo từng mức rủi ro | `BLOCKED` hoặc `WAITING_HUMAN` |
| Tính lũy nghiệm (Idempotency) | Khóa duy nhất trong sổ cái thực thi (execution ledger) | Kết quả hiện có hoặc `NEEDS_ATTENTION` |
| Mức độ rủi ro | Phân loại hành động trong registry, không dựa vào tiền tố tên tool | Cho phép / Phê duyệt / Chặn |
| Tần suất / Đồng thời | Hạn mức bền vững / xác nhận claim | `BLOCKED` |
| PII / Prompt Injection | Danh sách trắng trường / loại bỏ dữ liệu nhạy cảm trước sidecar/logging | Giảm bớt context / Chặn |

### Ma trận hành động có thẩm quyền (Authoritative action matrix)

| Hành động | Chế độ release ban đầu | Yêu cầu ở giai đoạn sau |
| --- | --- | --- |
| Đọc / tìm kiếm / phân loại / tóm tắt | Chỉ đọc / Chạy bóng (read-only/shadow) | Các bài test ACL và trích dẫn |
| Soạn nháp câu trả lời / báo giá / đề xuất task | Chỉ tạo bản nháp (draft only) | Con người xác nhận nội dung đã render |
| Task nội bộ / lời nhắc | Phê duyệt trước (approval first) | Tự động có giới hạn sau khi chứng minh tính lũy nghiệm/thẩm quyền |
| Chuyển giai đoạn Deal chưa kết thúc | Phê duyệt trước (approval first) | Tự động có giới hạn chỉ khi có trong allowlist rõ ràng và qua cổng release |
| Tin nhắn gửi khách hàng bên ngoài | Luôn cần phê duyệt (approval always) | Không tự động gửi tin trong kế hoạch này |
| Đóng Deal Thắng/Thua, thanh toán, massmail, xóa, gộp | Luôn cần phê duyệt (approval always) | Kiểm soát kép (dual-control) ở nơi chính sách yêu cầu |

## 6. Mục tiêu GraphRAG-lite (GraphRAG-lite target)

### 6.1 Phạm vi

MVP hỗ trợ **truy xuất cục bộ + duyệt quan hệ 1–2 bước (1–2 hop relational traversal)**. Các tính năng phân cụm Leiden / tóm tắt cộng đồng / DRIFT bị loại trừ cho đến khi có mô hình dữ liệu, benchmark và bằng chứng đánh giá riêng biệt.

Chỉ nạp các phiên bản nguồn được công bố rõ ràng:

- `help.Paragraph`: đúng ngôn ngữ, không phải bản nháp, đã xác thực khi chính sách yêu cầu, và hiển thị nhóm tương thích với tác nhân truy vấn.
- `crm.Product`: phân phạm vi theo phòng ban / ngữ cảnh được cấp quyền.

Tuyệt đối không đánh chỉ mục toàn cục đối với Deal, Payment, Contact, email riêng tư, chat khách hàng hay bản gỡ băng cuộc gọi. Khi quyền/phiên bản nguồn thay đổi hoặc bị thu hồi, vô hiệu hóa các chunk bị ảnh hưởng trước lần truy xuất tiếp theo.

### 6.2 Hợp đồng dữ liệu và trích dẫn (Data and citation contract)

Mỗi chunk/entity/relation lưu trữ `source_model`, `source_id`, phiên bản/mã băm nguồn, nhãn truy cập, ID lượt chạy chỉ mục, provider/model/số chiều/chuẩn hóa embedding, và thời gian tạo. Mỗi trích dẫn câu trả lời phải công khai phiên bản nguồn bất biến và `index_run_id`; trích dẫn được kiểm tra lại quyền truy cập nguồn trước khi gửi phản hồi.

Provider embedding có thể thay thế. Mặc định dùng embedding cục bộ cho dữ liệu nhạy cảm. Gemini embedding chỉ được dùng cho tập dữ liệu rủi ro thấp đã duyệt sau khi xem xét gói dịch vụ, chính sách lưu giữ dữ liệu, khu vực địa lý và DPA. Thay đổi model, số chiều hoặc độ đo khoảng cách đòi hỏi một lượt chạy chỉ mục mới và full reindex.

### 6.3 Thăng cấp chỉ mục (Index promotion)

Sử dụng một con trỏ chỉ mục active trên mỗi phạm vi/tenant. Dựng lượt chạy chỉ mục staging, xác thực số lượng nguồn / schema / tính hợp lệ của vector / truy vấn mẫu golden retrieval / các ca từ chối ACL, sau đó thăng cấp qua transaction + cập nhật phiên bản con trỏ có điều kiện. Tồn tại duy nhất một con trỏ active cho mỗi phạm vi. Rollback chỉ thay đổi con trỏ; tuyệt đối không xóa bằng chứng lượt chạy.

## 7. Di chuyển dữ liệu và triển khai (Migration and deployment)

### 7.1 Di chuyển PostgreSQL là một cổng độc lập

Database hiện tại là SQLite. PostgreSQL 16 + pgvector chỉ trở thành mục tiêu sau khi:

1. Hoàn tất kiểm kê production và đánh giá tính tương thích;
2. Diễn tập sao lưu và phục hồi;
3. Diễn tập di chuyển dữ liệu độc lập với việc xác thực checksum / số lượng dòng / phân quyền;
4. Có quyết định rollback và khung thời gian chuyển đổi (cutover window) đã được kiểm thử;
5. Các bài test tích hợp riêng cho PostgreSQL đối với pgvector và ngữ nghĩa transaction.

Không tự động hóa thao tác ghi của AI trước khi bằng chứng di chuyển dữ liệu được phê duyệt.

### 7.2 Tô-pô đề xuất ưu tiên máy ảo (VM-first topology)

**MỤC TIÊU (TARGET), chưa phải file compose hiện tại.** Tô-pô đề xuất ban đầu có 7 service: `nginx`, `django-web`, `llm-sidecar`, `postgres`, `redis`, `celery-indexer`, `celery-beat`. Chỉ bổ sung worker riêng biệt khi có yêu cầu cách ly hàng đợi đo đạc được.

Các chốt chặn vận hành tối thiểu: log có cấu trúc đã lọc PII, gửi cảnh báo khi lỗi tính sẵn sàng / error / hàng đợi / backup, sao lưu mã hóa, bằng chứng phục hồi hàng tháng, ghim chặt phiên bản phụ thuộc (dependency pinning), inject secret bên ngoài git, hạn mức token / tool / thời gian / đồng thời, và smoke test có xác thực.

## 8. Ranh giới dữ liệu Gemini (Gemini data boundary)

- Adapter nhà cung cấp sử dụng Google GenAI SDK chính thức và xác thực các phản hồi có cấu trúc bằng Pydantic.
- Các cam kết về lưu giữ dữ liệu, huấn luyện mô hình, xử lý theo vùng địa lý và lưu trữ phiên của provider vẫn chưa được xác minh cho đến khi hợp đồng, gói trả phí thực tế và cấu hình SDK được rà soát và ghi nhận.
- Chỉ gửi lượng context tối thiểu đã được làm sạch. Tuyệt đối không gửi toàn bộ dump dữ liệu CRM, thông tin đăng nhập, định danh thanh toán, lịch sử hội thoại riêng tư, hay log kiểm toán thô.
- Loại bỏ dữ liệu nhạy cảm bằng danh sách cho phép của trường và phân loại dữ liệu; chỉ dùng regex là không đủ.
- Chỉ ghi log các ID / mã băm kỹ thuật khi có thể; tuyệt đối không dùng email, số điện thoại, tên, session ID hay nội dung prompt thô làm nhãn chỉ số.

## 9. Các giai đoạn và chốt chặn bàn giao (Delivery phases and gates)

| Phase | Phạm vi | Chốt chặn bắt buộc |
| --- | --- | --- |
| 0 | Di chuyển DB / Phục hồi | Diễn tập phục hồi và phê duyệt cutover |
| 1 | Bóc tách service + Bản ghi control-plane | Bộ test hồi quy Admin hiện hữu vẫn pass 100% |
| 2 | Sidecar chỉ đọc chạy bóng | Các test trích dẫn, ACL, làm sạch PII, xử lý lỗi provider |
| 3 | Nháp / Phê duyệt / Bàn giao | Các test phê duyệt đồng thời, lũy nghiệm, kiểm toán/outbox |
| 4 | Tự động hóa nội bộ có giới hạn | Cổng release theo từng tool và bằng chứng rollback |
| 5 | Đa kênh / Analytics / VoIP / Marketing | Bằng chứng bảo mật / E2E / tải chuyên biệt cho từng năng lực |

## 10. Các chốt chặn phát hành bắt buộc (Mandatory release gates)

1. Từ chối truy cập chéo phòng ban;
2. Tính lũy nghiệm khi sự kiện bị trùng lặp hoặc phê duyệt hai lần;
3. Bản nháp không bao giờ gửi ra bên ngoài khi chưa có cấp quyền;
4. Timeout của tool sau khi ghi dữ liệu phải ghi nhận `NEEDS_ATTENTION`, không retry;
5. Thu hồi quyền truy cập nguồn lập tức xóa quyền xem trong GraphRAG;
6. Tính toàn vẹn của nguồn trích dẫn / phiên bản / chỉ mục;
7. Làm sạch PII trong log, checkpoint, context của provider và fixture đánh giá;
8. Bằng chứng rollback triển khai và phục hồi cơ sở dữ liệu.

## Tài liệu tham khảo (References)

- [Tô-pô năng lực Agent](agents/README.md)
- [Thực thi LangGraph sidecar](langgraph_sidecar_execution.md)
- [Điều phối Agent 1](agents/agent_1_orchestrator.md)
- [Tri thức GraphRAG-lite Agent 2](agents/agent_2_graphrag_knowledge.md)
- [Kế hoạch chuẩn Stage I](plans/260928-multi-agent-crm-stage-i/plan.md)
- [Kế hoạch chuẩn Stage I](../plans/260928-multi-agent-crm-stage-i/plan.md)
- [Modules và luồng dữ liệu](modules_and_dataflows.md)
- [Personas và kịch bản sử dụng](personas_and_use_cases.md)
- Tham chiếu cục bộ RecSys-MLops: `/home/nhattu/WorkSpace/MyProjects/RecSys-MLops`
