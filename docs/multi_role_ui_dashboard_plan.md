# Kế hoạch dashboard theo quyền — Axiom CRM

> **Trạng thái:** REVISED DRAFT — chưa tạo capability AI mới.  
> **Phạm vi:** Sửa dashboard Django Admin theo role, scope và permission đang tồn tại; từng lát AI chỉ hiển thị khi canonical plan có code, migration, test và deploy evidence.  
> **Nguồn sự thật:** code AS-IS, permission Django, `docs/personas_and_use_cases.md`, `docs/modules_and_dataflows.md`, `docs/feature-execution-roadmap.md`, `docs/site/ai-delivery-status.md`.

---

## 1. Mục tiêu, phạm vi, giới hạn

### Mục tiêu phát hành đầu tiên

1. Mọi người dùng hợp lệ mở trang chủ CRM với shell Admin, stylesheet, sidebar và theme đầy đủ.
2. Dashboard chỉ hiển thị số liệu, shortcut và widget thuộc scope server-side của actor.
3. Sidebar tiếp tục lấy từ `available_apps`; không tạo menu role hardcode song song với Django permission.
4. Sales và Task có workspace đọc dữ liệu AS-IS có ích ngay; không cần sidecar, SPA hay migration.
5. Không để card, chart, AI text hoặc link tiết lộ record/route ngoài quyền.

### Không thuộc release này

- Không tạo `agent_runtime`, sidecar, GraphRAG, WebSocket, telemetry AI, omnichannel inbox, VoIP screen pop, vector deduplication hoặc SPA/BFF.
- Không biến draft/proposal AI thành thao tác tự động.
- Không đổi permission model, group membership, schema Deal/Task hay luồng Admin hiện hữu.
- Chưa làm phân quyền chi tiết cho từng đối tượng sử dụng (actor) là end-user (object-level policies, portal khách hàng, granular actor controls); release hiện tại tập trung chuẩn hóa dashboard theo vai trò nội bộ CRM.
- Không công bố KPI, latency, uplift hay số lượng test chưa có evidence chạy thật.

### Sự cố cần chặn

Tài khoản non-superuser như `iamsales` từng nhận dashboard thiếu base shell/CSS và widget không đúng thẩm quyền. `CrmSite.index()` đã cung cấp `app_list`; `CrmSite.each_context()` đã tạo `available_apps` theo permission và counter (`common/site/crmsite.py:84-113`, `common/site/crmsite.py:126-146`). Release đầu phải tái dùng hai context này, không dựng navigation riêng.

---

## 2. Sự thật kỹ thuật đã xác minh

| Chủ đề | Sự thật AS-IS | Hệ quả thiết kế |
| --- | --- | --- |
| Role flags | Middleware gán `is_superoperator`, `is_operator`, `is_chief`, `is_manager`, `is_accountant`, `is_task_operator`, `is_department_head` từ group (`common/utils/usermiddleware.py:76-90`). | Persona chỉ chọn bố cục dashboard; không cấp quyền. Không dùng group giả định `Global sales`. |
| Department | Superuser/chief/superoperator/accountant có thể chọn department qua query/session; user khác bị gán department đầu tiên và `is_chief=False` (`common/utils/usermiddleware.py:49-73`). | Mọi KPI/filter phải dùng department đã được server resolve trong request, không nhận department từ browser payload. |
| CRM scope | `CrmModelAdmin.get_queryset()` giới hạn theo `department_id`; superoperator xem departments thuộc group (`crm/site/crmmodeladmin.py:238-248`). | Dashboard CRM phải gọi cùng scope helper sau khi tách không đổi behavior; cấm truy vấn model thô rồi tự lọc khác logic. |
| Sales ownership | Deal có `owner` kế thừa từ `Base`, `co_owner`, `department`, `stage`, `next_step_date`, `amount`, `currency` (`crm/models/deal.py:11-186`). | Sales “của tôi” là tập scoped CRM rồi thu hẹp `owner OR co_owner`; không được vượt department scope. |
| Task scope | Task quyền hiện hữu gồm `owner`, `co_owner`, `responsible`, `subscribers`, task cha/subtask; `task_operator` có scope rộng hơn (`tasks/site/tasksbasemodeladmin.py:251-282`). | Không dùng `responsible` đơn lẻ cho Task dashboard. Tái dùng scope Task chung. |
| Navigation | Django đã tạo `available_apps` sau model permission và thêm counters (`common/site/crmsite.py:126-146`). | Shortcut/link dashboard phải là tập con của `available_apps` hoặc được kiểm tra permission phía server trước render. |
| Theme | `templates/admin/base.html` đã nạp nav sidebar/theme script; `templates/admin/nav_sidebar.html` có toggle/search với nhãn ARIA; `axiom_theme.css` đã có dark mode. | Sửa nguyên nhân shell bị thiếu trước; không thay toàn bộ base template hay tạo sidebar thứ hai. |
| AI target | Agent runtime, sidecar, GraphRAG, proposal/approval ledger, telemetry đều chưa triển khai (`docs/agents/README.md:1-36`). | Widget AI phải là unavailable/empty state rõ ràng đến khi capability có evidence phát hành. |

---

## 3. Mô hình authorization và dashboard dispatch

### 3.1 Quy tắc bất biến

- Django session, group, object permission và scoped queryset là authority. Client không được chọn role, department, record, risk tier hoặc permission.
- `dashboard_kind` chỉ quyết định composition. Nó không thay thế `has_view_permission`, `get_queryset`, object permission hay backend authorization.
- User đa role nhận **một primary dashboard** theo precedence xác định, nhưng không nhận thêm record/action ngoài quyền hiện hữu.
- Link ẩn không phải kiểm soát truy cập. Deep link tới model/action cấm vẫn phải bị Django từ chối hoặc redirect theo behavior hiện hữu.
- `available_apps` luôn là nguồn navigation. Dashboard không render app/model URL chỉ vì persona “nên cần”.

### 3.2 Primary dashboard resolver đề xuất

Tạo một resolver thuần, server-side, trả về `kind`, `capabilities`, scope hiện hành và template. Không đặt chuỗi group/lệnh quyền trong Django template.

| Thứ tự | Điều kiện capability đã derive | Primary dashboard | Ghi chú |
|---:| --- | --- | --- |
| 1 | `is_superuser` | `admin_ops` | Quyền vẫn do Django Admin quyết định. |
| 2 | `is_superoperator` | `admin_ops` | Không gộp vào Operator; đây là scope đa department. |
| 3 | `is_chief` | `chief` | Áp dụng department selection từ session. |
| 4 | `is_operator` | `operator` | Intake AS-IS trong department, không phải omnichannel AI. |
| 5 | `is_manager` | `sales` | Workspace deal own/co-owned sau CRM scope. |
| 6 | `is_task_operator` | `task` | Scope Task hiện hữu, không chỉ `responsible`. |
| 7 | còn lại | `general` | Safe dashboard chỉ có app navigation và shortcut đã authorized. |

`is_department_head` và `is_accountant` là capability bổ sung; không tự map thành Executive hay Sales nếu chưa có policy explicit. Resolver phải trả toàn bộ capability để template chỉ render module đã được policy cho phép.

### 3.3 Candidate file ownership

| File | Thay đổi dự kiến | Ranh giới |
| --- | --- | --- |
| `common/site/crmsite.py` | Gọi resolver/context dashboard từ `CrmSite.index()`. | Giữ nguyên contract `app_list`, `available_apps`, counters. |
| `common/site/dashboard.py` *(mới, tối thiểu)* | Resolver role + context builder read-only + contract typed/dict. | Không chứa policy mutation hay ORM raw vượt scoped helpers. |
| `crm/site/crmmodeladmin.py` | Tách scope CRM không đổi behavior thành helper dùng chung. | Admin và dashboard cùng gọi, test parity bắt buộc. |
| `tasks/site/tasksbasemodeladmin.py` | Tách scope Task không đổi behavior thành helper dùng chung. | Giữ logic owner/co-owner/responsible/subscribers/parent task. |
| `templates/admin/index.html` | Shared dashboard shell gọi include theo `dashboard.kind`. | Không viết điều kiện quyền phức tạp trong template. |
| `templates/admin/dashboards/` | Chỉ thêm partial khi phase tương ứng đạt gate. | Không scaffold 5 dashboard rỗng từ đầu. |
| `common/static/common/css/axiom_theme.css` | CSS namespaced cho dashboard khi thật sự cần. | Giữ sidebar/theme tokens hiện có; không sửa global vô cớ. |
| `tests/` | Unit/integration/browser regression. | Mở rộng fixture expected permission nếu permission thật thay đổi. |

---

## 4. Contract dữ liệu dashboard

### 4.1 Context bắt buộc

`get_dashboard_context(request)` chỉ trả dữ liệu đã server-scope:

```text
DashboardContext
├── kind: admin_ops | chief | operator | sales | task | general
├── generated_at: timezone-aware timestamp
├── scope: display-safe label; không tin client supplied id
├── navigation: available_apps đã permission-filtered
├── modules: mỗi module có state + data/empty_reason
└── links: chỉ URL Django đã authorized
```

Module state cố định:

| State | Khi dùng | Render |
| --- | --- | --- |
| `ready` | AS-IS data/query có quyền, kết quả hợp lệ. | Data, thời điểm cập nhật, link authorized. |
| `empty` | User có quyền nhưng scope chưa có record. | Empty state + shortcut hợp lệ, không số giả. |
| `unavailable` | Capability target chưa có code/release. | Nhãn “Chưa phát hành”; không nút action giả. |
| `error` | Query/service lỗi đã được xử lý ở boundary. | Thông báo trung tính, retry điều hướng trang; không lộ exception/PII. |

Không cache ở Phase 1. Sau khi đo query count và latency, cache tối đa 60 giây chỉ khi cache key chứa actor id, resolved department scope, language, timezone và revision/invalidation phù hợp. Không dùng cache chung có thể làm lộ count/record giữa users.

### 4.2 Quy tắc scope theo module

| Module | Nguồn dữ liệu | Scope bắt buộc | Không được làm |
| --- | --- | --- | --- |
| Sales My Deals | shared CRM-scoped Deal queryset → `owner=user OR co_owner=user` | Department/server scope trước ownership. | `Deal.objects` trực tiếp, sum toàn công ty, query `co_owner` ngoài scope. |
| Leads mới | shared CRM-scoped Lead queryset | Scope CRM; khoảng thời gian dùng `creation_date` timezone-aware. | Tuyên bố SLA “24h” nếu không có policy/đồng hồ nghiệp vụ. |
| Task workload | shared Task-scoped queryset | Owner/co-owner/responsible/subscriber/task-child theo helper hiện hữu. | Lọc `responsible=user` đơn lẻ. |
| Requests/Operator | shared CRM Request scope và flow hiện hữu | Department + model permission. | Gắn nhãn AI dedup hoặc merge action chưa phát hành. |
| Chief aggregate | scoped CRM/analytics data | Resolved department/all-department policy, currency policy. | Bypass `department_id`; global aggregate mặc định. |
| Admin/Ops | `available_apps`, health AS-IS | Django Admin permission. | Hiển thị RAG/agent health như data thật. |

### 4.3 Định nghĩa KPI, funnel, pipeline và báo cáo

Không ghi số mẫu như “320M/500M”, “68%” hoặc stage cố định vào UI production. Mọi card cần label, công thức, scope, as-of timestamp, trạng thái empty/error và link drill-down đã authorized.

| Bề mặt | Dữ liệu/phép tính hợp lệ ban đầu | Điều kiện trước render | Chưa được hứa |
| --- | --- | --- | --- |
| **Stat tile** | count Deals active/relevant; count Leads trong cửa sổ thời gian; count Tasks overdue/active từ scoped query. | Không có mẫu số → `—`, không chia 0. | KPI doanh số target nếu chưa có nguồn target được phê duyệt. |
| **Pipeline funnel** | Group theo `Stage` đã cấu hình, ordered bằng `index_number`; mỗi stage count + amount trong **một currency**. | Không đặt 5 stage cố định; stage không có record vẫn hiển thị khi active/configured. | Conversion/velocity nếu chưa có event timestamps chuẩn. |
| **Deal list / next step** | Top N deal scoped, `next_step`, `next_step_date`, stage, amount, currency; thứ tự urgent/rồi date. | Mỗi row link change-view chỉ khi authorized. | Nhắc/đổi stage tự động. |
| **Win/close metric** | Chỉ sau khi product owner chốt denominator/window, dùng `Stage.success_stage`, `win_closing_date` và closing logic có test. | Công thức + window hiển thị cho user. | “Win rate” suy đoán từ stage hiện tại. |
| **Revenue / total amount** | Group theo currency, hoặc sử dụng base-currency conversion đã có nguồn rate/as-of rõ ràng. | Currency code/symbol và as-of visible. | Cộng lẫn currency vào một hero number. |
| **Department report** | Read-only aggregate scope-safe; một metric/một trục. | Dataset timestamp, filter scope và table fallback. | Dual-axis, ranking có thể đổi màu entity, forecast không có model/evidence. |

#### Quy tắc biểu diễn dữ liệu

- Chọn **stat tile** cho một headline; không vẽ chart để trang trí.
- Funnel dùng một series ordered theo Stage. Nhãn stage/count/amount trực tiếp; có bảng dữ liệu tương đương.
- Report nhiều series: legend luôn có khi từ hai series; entity giữ màu cố định sau filter; series thứ chín gộp `Khác` hoặc facet, không tự sinh màu.
- Không dual-axis. Hai đơn vị khác nhau dùng hai biểu đồ/tables riêng hoặc indexed base đã được product owner phê duyệt.
- Status color chỉ dành `good/warning/serious/critical`, luôn kèm icon + text; không dùng màu là tín hiệu duy nhất.
- Text/label dùng ink tokens, không tô theo series color. Border 1px/hairline, grid và axis recessive.
- Categorical palette, light/dark surface chỉ được chốt khi implement chart; chạy `validate_palette.js` của skill `dataviz` ở cả light và dark trước ship.
- Chart interactive về sau phải có hover target/tooltip, keyboard/table fallback. Server-render Phase 1 không cần chart nếu stat/list đủ trả lời câu hỏi.

---

## 5. Bố cục role theo capability hiện hữu

### 5.1 Shared shell

- Tái dùng `admin/base.html`, `admin/base_site.html`, nav sidebar, theme toggle, i18n và `available_apps` hiện hữu.
- Main content có landmarks `main`, `section`, heading hierarchy; sidebar toggle/search giữ accessible name.
- Không dùng `Inter`, `Roboto`, `Arial`, emoji hoặc shadow nặng. Kế thừa font token hiện hữu; nếu bổ sung font, chỉ dùng font đã được phê duyệt/lưu trong product như Geist Sans hoặc SF Pro-compatible stack.
- CTA chỉ xuất hiện nếu matching model/action đã permission-check; prefer link Django Admin đang tồn tại hơn endpoint mới.

### 5.2 Sales — first read-only slice

| Module | Phase 2 content | State hiện tại |
| --- | --- | --- |
| My pipeline | Scoped own/co-owned Deal counts theo Stage cấu hình động. | AS-IS data, sau scope-helper parity. |
| Next steps | Danh sách deal có `next_step_date`, link tới deal authorized. | AS-IS data. |
| New leads | Count/list scoped Lead theo cửa sổ thời gian đã ghi rõ. | AS-IS data. |
| Smart reply / product guidance | `unavailable`. | TARGET; UI chưa render card action. |
| Sales forecast / velocity | `unavailable` hoặc stat hợp lệ đã định nghĩa. | Cần data contract/evidence riêng. |

### 5.3 Task — first read-only slice

| Module | Phase 3 content | State hiện tại |
| --- | --- | --- |
| My work | Scoped Task list, due/next-step dates, priority, active state. | AS-IS data. |
| Overdue / due soon | Count/list theo timezone server/user đã xác định. | AS-IS data. |
| Memo-derived tasks | Link tới Memo/Task có quyền. | AS-IS task/memo data. |
| AI decomposition / workload suggestion | `unavailable`. | TARGET draft-only capability. |

### 5.4 Operator

| Module | Release trong dashboard | Boundary |
| --- | --- | --- |
| Request queue | Scoped Request links/counts đang tồn tại. | Permission + department server-side. |
| Duplicate indication | Chỉ biểu thị `verification_required`/heuristic AS-IS nếu source cho phép. | Không tự merge/attach/convert. |
| Conversion | Link tới Admin flow hiện hữu khi user có quyền. | Không có “one click AI conversion”. |
| Intake omnichannel / handoff | `unavailable`. | TARGET; cần event/outbox/idempotency/handoff models. |

### 5.5 Chief và Admin/Ops

| Dashboard | Release đầu | Target chỉ sau gate |
| --- | --- | --- |
| Chief | Scoped, read-only aggregate hợp lệ; existing Admin navigation; department selector hiện hữu. | Proposal approval cockpit, NLQ, forecast, agent approvals. |
| Admin/Ops | App navigation, existing Admin health/config pages authorized. | Agent telemetry, knowledge-index status, release control UI. |

Mọi proposal/approval target, sau khi capability tồn tại, phải hiển thị: immutable diff, evidence/revision, actor-record scope, risk class, contract/release version, approve/reject, terminal execution/audit result. Không hiện “thành công” trước khi execution ledger có terminal state (`docs/personas_and_use_cases.md:69-73`).

---

## 6. Accessibility, responsive, i18n và privacy

### Accessibility baseline

- Native link/button cho interactive controls; focus-visible không bị CSS reset; keyboard order khớp visual order.
- Touch target tối thiểu 44×44px trên mobile.
- Status không dựa màu; icon+text, contrast đạt WCAG AA cho text/border state.
- Table/list fallback cho funnel/report; number có localized formatting và accessible label gồm metric, scope, timestamp.
- Empty/error state không dùng illustration/text trang trí thay nội dung; card heading giải thích dữ liệu nào thiếu.
- Không render AI/source raw HTML. Django autoescape mặc định; rich/trusted content phải có sanitize contract riêng.

### Responsive matrix

| Viewport | Quy tắc | Bằng chứng |
|---:|---|---|
| 375px | Một cột, sidebar toggle usable, CTA không tràn, table scroll container riêng. | Chrome snapshot + keyboard check. |
| 768px | KPI wrap 2 cột khi hợp lý, filter không che content. | Chrome snapshot light/dark. |
| 1440px | Grid không kéo metric quá rộng, sidebar/main không overlap. | Chrome snapshot light/dark. |

Mọi copy mới qua `{% translate %}` / locale workflow; không hardcode Vietnamese-only text vào template. Timestamp, currency và date dùng localization hiện hành.

---

## 7. Lộ trình thực thi và release gates

| Phase | Outcome nhỏ nhất | Việc thực hiện | Gate trước phase kế tiếp |
|---:| --- | --- | --- |
| 0 — Baseline | Reproduce lỗi non-superuser. | Chụp Chrome baseline `iamsales`/fixture role; record console/network CSS failure; chụp desktop/mobile. | Có reproduction + expected shell screenshot; không sửa dựa ảnh cũ. |
| 1 — Shell + dispatch | Index luôn giữ base shell và nav permission-aware. | Add resolver tối thiểu; `CrmSite.index()` set `dashboard`; shared index shell; nav lấy `available_apps`; general fallback. | Unit resolver matrix; `tests/test_base.py` menu/perms pass; direct links không thay behavior. |
| 2 — Scope parity | Một nguồn truth cho dashboard/Admin query scope. | Extract CRM/Task scope helpers không đổi semantics; Admin cũ và dashboard gọi chung; thêm parity test. | Sales/task cross-department và co-owner/subscriber denial tests pass. |
| 3 — Sales read-only | Sales My Work hữu dụng, không AI. | Stat/list/funnel dynamic stage từ scoped data; currency-safe numbers; empty state. | Sales sees own/co-owned within scope only; no system aggregate; visual/a11y checks pass. |
| 4 — Task + Operator AS-IS | Workload và Requests không data leak. | Task workload/list qua shared scope; Operator request queue/AS-IS duplicate indicator. | Matrix owner/co-owner/responsible/subscriber/task_operator + department passes. |
| 5 — Chief/Admin read-only | Scoped aggregate và Ops navigation không claim target state. | Add only verified aggregates and existing links; unavailable state for target capability. | Department session selector and multi-role precedence tests pass. |
| 6 — Target capability slices | One target capability per canonical plan gate. | Follow `docs/feature-execution-roadmap.md`; add UI only with domain contract/API/migration/test/rollback. | Authorization, idempotency, evidence, audit, recovery, privacy gates from `docs/personas_and_use_cases.md:75-88`. |
| 7 — Rollout | Reversible production delivery. | Canary test users → internal cohort → wider release; retain existing index fallback behind setting. | Screenshot diff, browser suite, Django suite, logs free of PII/secrets. |

Không thêm feature flag framework. Một Django setting boolean (`ROLE_DASHBOARD_ENABLED`) đủ cho canary/rollback Phase 1; default fallback là index hiện hữu. Xóa setting sau full rollout ổn định thay vì giữ compatibility mãi.

---

## 8. Test matrix và acceptance criteria

### 8.1 Server-side tests

| Test | Bằng chứng phải có |
|---|---|
| Resolver precedence | Superuser, superoperator, chief, operator, manager, task operator, no-role và multi-role xác định primary kind; không thay permission. |
| Department state | Superuser/chief/superoperator/accountant với `department`, session `department_id`, `all`; user thường không spoof scope. |
| CRM scope parity | Dashboard queryset bằng Admin queryset trước ownership refinement; Sales own/co-owned không xem record ngoài department. |
| Task scope parity | Owner, co-owner, responsible, subscriber, parent/subtask và `task_operator` đúng behavior hiện hữu. |
| Navigation | `available_apps`/`app_list` không thay đổi ngoài dashboard shell; cập nhật `tests/main_menu_data.py` chỉ nếu permission thật thay đổi. |
| Deep links | Mỗi shortcut cấm không accessible qua URL trực tiếp; mỗi shortcut visible mở đúng Admin route. |
| Metrics | Zero denominator, no stage, no record, multiple currency, timezone boundary, inactive/relevant records. |
| Template safety | Missing optional field/source render `empty`/`unavailable`, không 500/stack trace/raw HTML. |

### 8.2 Browser acceptance

Dùng Playwright trên Chrome thật, không chỉ unit test:

1. Login bằng fixture accounts đại diện cho từng role; không dựa tên production như `IamSALES` nếu fixture không có.
2. Mở index, verify base stylesheet/sidebar/theme toggle/search/semantic landmarks.
3. Check visible KPI/list/funnel match actor scope và không có global data cho Sales.
4. Mở deep link cấm từ URL; verify backend enforcement.
5. Snapshot 375/768/1440px ở light/dark; tab qua sidebar, CTA, filter/link; check focus and overflow.
6. Check console errors và screenshot regression trước/sau.

### Definition of Done cho Phase 3 Sales

- `iamsales`/manager fixture render shell hoàn chỉnh, không content raw/vỡ grid.
- Chỉ scoped own/co-owned Deals, allowed Leads và authorized links xuất hiện.
- Funnel stage động, currency-safe, zero/empty state đúng.
- Không có Smart Reply, telemetry, RAG, HITL hoặc action target giả.
- Django regression + role/deep-link tests + Chrome matrix pass với evidence đính kèm release.

---

## 9. Rủi ro và rollback

| Rủi ro | Phòng ngừa | Rollback |
| --- | --- | --- |
| Role resolver đổi UI cho multi-role user | Explicit precedence unit matrix; canary fixture. | `ROLE_DASHBOARD_ENABLED=False`, trả về `admin/index.html` cũ. |
| Dashboard lệch scope Admin | Tách shared helper + parity test trước dashboard data. | Disable module/context; Admin queryset giữ behavior cũ. |
| Cross-department cache leak | No cache Phase 1; cache key/invalidation review sau measurement. | Flush namespace/disable cache, không migration. |
| Template override phá CSS/sidebar | Baseline screenshot + retain base blocks/`available_apps`. | Roll back template/static deploy, không sửa permission. |
| UI hứa AI chưa có | State matrix `unavailable`; status page vẫn Planned/TARGET. | Remove target card; không sửa published status nếu chưa có evidence. |
| Chart diễn giải sai | Stat/list first; metric definition/currency/window required; table fallback. | Hide chart/module, giữ drill-down Admin data. |

---

## 10. Quyết định cần chốt trước từng capability TARGET

1. Owner của KPI target sales và currency conversion source/as-of rule.
2. Định nghĩa win-rate denominator/window và source timestamp audit được.
3. Chief/superoperator policy cho aggregate cross-department, đặc biệt dữ liệu currency/PII.
4. Từng proposal action: risk class, authorized approver, immutable evidence, idempotency key, ledger/recovery contract.
5. Measurement contract trước khi đặt SLO cho telemetry, forecast, RAG, inbox hoặc VoIP.

**Kết luận:** Bắt đầu bằng Dashboard Django Admin read-only, scope-safe và screenshot-verified. AI/HITL/GraphRAG/telemetry là capability tương lai có gate riêng, không phải placeholder hành động trong dashboard hiện tại.

