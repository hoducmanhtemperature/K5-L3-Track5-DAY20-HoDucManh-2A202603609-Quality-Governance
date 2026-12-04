# Hợp đồng dữ liệu và giao diện

Một envelope gồm `op`, `after`, `source`, `ingest_id` và `ingest_ts`. `source.source_seq` của Day 20 tương ứng `source.lsn` ở Day 18 và `source_seq` trong Silver Day 19. `ingest_id` định danh lần nhận, còn `ingest_ts` ghi thời gian nhận theo UTC. Khoảng dữ liệu dùng mốc nửa mở `[start, cutoff)`.

`day19_run_manifest.json` minh họa bàn giao `bronze.order_receipts` dưới tên `bronze.order_events` của Day 20. Adapter cũng đọc manifest thực tế của Day 19 khi upstream cung cấp snapshot `silver.orders` làm đầu vào Bronze. Facet `version` nhận `delta:14` hoặc `iceberg:<snapshot_id>`. Day 28 dùng lại serializer ở `lib/runevent.py` với các schema OpenLineage kèm theo.

| CP | Hàm tại `lab_api.py` |
|---|---|
| CP1 | `summarize_rule(rule, eligible_count, bad_ids)`, `decide_action(results)` |
| CP2 | `validate_envelope(raw)`, `deduplicate(events)`, `reconcile(con, candidate_id, cutoff)` |
| CP3 | `classify_changes(base, proposed)`, `required_bump(changes)`, `contract_gate(base, proposed, migration, trusted_approvals, ownership, rows)` |
| CP4 | `build_run_event(context, event_type, inputs, outputs, column_edges)`, `trace_impact(events, origin, run_ids, expected_edges)` |
| CP5 | `detect_pii(value)`, `find_pii_spans(text)`, `classify_columns(samples, threshold=0.8)`, `decide(principal, request)`, `read_orders(con, decision)` |

`run` trả 0 khi `PUBLISH`, 2 khi `HOLD`, 1 khi lỗi thực thi. `ci` trả 0 khi `PASS`, 2 khi `BLOCK`, 1 khi lỗi thực thi. `ci-matrix` trả 0 khi ba kết luận khớp kỳ vọng, 2 khi sai kết luận, 1 khi lỗi thực thi. `baseline` trả 0 khi đã ghi bằng chứng và 1 khi lỗi thực thi. `evaluate.py` trả 0 sau lượt chấm hoàn chỉnh, 1 nếu có phép kiểm lỗi thực thi và 2 khi lỗi môi trường hoặc tham số.

## Schema và đơn vị đo

| Đầu vào | Trường và kiểu |
|---|---|
| CDC envelope | `op` là `c` hoặc `u`. `source.source_seq` là số nguyên không âm trong miền BIGINT, loại boolean. `ingest_id` là chuỗi không rỗng. Mốc nhận và mốc sự kiện là UTC ISO 8601 có `Z`. |
| `after` | `order_id`, `customer_id`, `status`, `amount_vnd`, `currency`, `event_at`, `delivery_note`. Amount hợp lệ là số nguyên VND không âm. Miền trạng thái gồm `pending`, `paid`, `cancelled`, `refunded`. |
| `scope` cho SQL | `unit_id` là ID của đơn vị trả về. `amount_is_integer` phản ánh kiểu gốc. Q01 và Q05 dùng khóa `(order_id, source_seq)`, Q02 dùng `(order_id, cutoff_utc)`, Q03, Q04 và Q06 dùng lần nhận. |
| Ledger và snapshot | Ledger nối theo `(order_id, source_seq)`, snapshot nối theo `(order_id, cutoff_utc)`. Cutoff và timestamp DuckDB trong harness lưu theo UTC. |
| Gold | Grain `(cutoff_utc, order_date_utc, region, currency)`. Bằng chứng có `row_count`, `amount_vnd` và quyết định công bố. |
| View agent | `order_id`, `region`, `order_status`, `amount_vnd`, `masked_email` và `delivery_note` đã xử lý. |
| Audit | Một dòng mỗi request gồm `request_id`, `event_time`, `principal_id`, `action`, `resource`, `region`, `decision`, `reason`, `row_count`. |

Kiểu dữ liệu Python và các trường của kết quả nằm trong `lib/types.py`. Giữ nguyên chữ ký và kiểu trả về của từng hàm ở `starter/`. [Schema envelope](../schemas/envelope.schema.json), [schema manifest Day 19](../schemas/day19-run-manifest.schema.json)

## Quy tắc Q01–Q06

Mỗi truy vấn trả một cột `unit_id` gồm các đơn vị vi phạm trong `scope`. Mẫu số là số `unit_id` phân biệt trong `scope` và do harness tính.

| Rule | Đơn vị | Một đơn vị vi phạm khi | Ngưỡng đạt, severity, action |
|---|---|---|---|
| Q01 accuracy | `order_id/source_seq` | Ledger không có dòng cùng khóa, hoặc `amount_vnd` khác ledger | 100, `ERROR`, `HOLD` |
| Q02 consistency | Đơn tại cutoff | Snapshot không có dòng cùng `(order_id, cutoff_utc)`, hoặc `status` khác | 100, `ERROR`, `HOLD` |
| Q03 completeness | Lần nhận | `customer_id` là NULL hoặc chỉ gồm ký tự trắng (dấu cách, tab, xuống dòng; `trim` mặc định của DuckDB chỉ bỏ dấu cách) | 100, `ERROR`, `QUARANTINE` |
| Q04 validity | Lần nhận | `amount_is_integer` sai, `amount_vnd` NULL hoặc âm, `status` NULL hoặc ngoài `pending`, `paid`, `cancelled`, `refunded`. Q04 không kiểm `currency` | 100, `ERROR`, `QUARANTINE` |
| Q05 uniqueness | `order_id/source_seq` | Khóa xuất hiện nhiều hơn một hàng; mỗi khóa tính một lần | 100, `WARN`, `WARN` |
| Q06 timeliness | Lần nhận | `ingest_ts − event_at` nhỏ hơn 0 s (nhận trước khi phát sinh) hoặc lớn hơn 300 s | 95, `WARN`, `WARN` |

## Giá trị và định dạng kết quả

Các chuỗi dưới đây là một phần của giao diện; phép kiểm so đúng từng ký tự.

### CP1

- `RuleResult.bad_ids`: danh sách không trùng, đã sắp xếp. Số ID lỗi lớn hơn mẫu số là lỗi (`ValueError`).
- `pass_rate = (eligible − bad) / eligible`. `outcome` là `PASS` khi `(eligible − bad) * 100 >= threshold * eligible`, ngược lại `FAIL`. Mẫu số 0 cho `outcome = NO_DATA`, `pass_rate = None`.
- `action`: `PASS` khi outcome đạt, action của rule khi `FAIL`. Với `NO_DATA`, rule severity `WARN` cho `WARN`, severity khác cho `HOLD`.
- `decide_action`: mức nặng nhất theo thứ tự `PASS` < `WARN` < `QUARANTINE` < `HOLD`; danh sách rỗng cho `PASS`.

### CP2 · Mã lỗi Bronze, theo thứ tự kiểm

| Thứ tự | Mã | Điều kiện |
|---:|---|---|
| 1 | `BAD_OP` | Giá trị không phải object, hoặc `op` khác `c`, `u` |
| 2 | `MISSING_AFTER` | `after` không phải object |
| 3 | `MISSING_SOURCE` | `source` không phải object |
| 4 | `EMPTY_ORDER_ID` | `after.order_id` không phải chuỗi, hoặc rỗng sau trim |
| 5 | `BAD_SOURCE_SEQ` | `source.source_seq` không phải số nguyên trong `[0, 2^63)`; boolean là sai kiểu |
| 6 | `BAD_TIMESTAMP` | `after.event_at` hoặc `ingest_ts` không được `parse_utc` chấp nhận |
| 7 | `BAD_INGEST_ID` | `ingest_id` không phải chuỗi, hoặc rỗng sau trim |

- `Event.payload` gồm mọi trường nghiệp vụ trong `after`, kể cả `delivery_note`. `ingest_id` và `ingest_ts` chỉ mô tả lần nhận nên không biến replay thành xung đột.
- `DedupResult`: `kept` giữ một `Event` cho mỗi khóa không xung đột (lần nhận nhỏ nhất theo `(ingest_ts, ingest_id)`); `replayed_ids` và `quarantined_ids` là danh sách `ingest_id` đã sắp xếp.
- `GateResult.decision`: `PUBLISH` hoặc `HOLD`. `reason`: `UPSTREAM_HOLD`, `EMPTY_SILVER`, `GROUP_MISMATCH`, `RECONCILED`, xét theo thứ tự này. `group_diffs` và `order_diffs` lấy từ `lib/db.py` (`compare_groups` trả bộ ba `(upstream_hold, silver_count, group_diffs)`; lệch cutoff được trả như một phần tử của `group_diffs`).

### CP3

- `Change.kind`: `REMOVE`, `ADD`, `TYPE`, `REQUIRED`, `ENUM`, `DESCRIPTION`, `CLASSIFICATION`, `PRIMARY_KEY`. Phép kiểm công khai xét `kind` ở ca đổi tên và ca thay đổi tương thích; ca phá tương thích chỉ xét `classification`.
- `CiResult.decision`: `PASS` hoặc `BLOCK`. `reason` khi `BLOCK` theo [CONTRACT_RULES](CONTRACT_RULES.md); khi `PASS` là `COMPATIBLE_CHANGE` (không tăng major) hoặc `MIGRATION_VERIFIED` (tăng major).
- `fixture_check`: `SKIPPED` khi bị chặn trước bước fixture, `PASS` hoặc `FAIL` khi đã chạy.

### CP4

- `ImpactResult.coverage`: chuỗi `"n/m"` (số cạnh kỳ vọng quan sát được trên tổng cạnh kỳ vọng). `observed_edges`: `ColumnEdge` không trùng, đã sắp xếp.
- `impacts` và `paths` dùng khóa `"<dataset>/<field>"`, ví dụ `serving.orders_agent/order_status`, không gồm cột gốc. Giá trị `impacts`: `CONFIRMED_IMPACT` hoặc `POSSIBLE_IMPACT`. Giá trị `paths`: danh sách `ColumnRef` từ cột gốc tới cột đích, ưu tiên đường quan sát.
- Chỉ run thuộc `run_ids` có đúng hai sự kiện `START` rồi `COMPLETE` của cùng job mới đóng góp cạnh.

### CP5

- `Decision(allow, reason, region)`: `reason` theo [POLICY](POLICY.md); `region` chỉ có khi cho phép và lấy từ principal.
- `PiiSpan(start, end, type)`: `end` loại trừ; `type` là `EMAIL`, `PHONE`, `NATIONAL_ID`. Định dạng nhận dạng, nhãn cột và dạng che email ở [POLICY](POLICY.md).

## Lệnh hỗ trợ

- `preflight`, `check CP<n>` và `all` trả 0 khi đạt và 1 khi lỗi thực thi hoặc thiếu điều kiện. `all` trả 2 khi quyết định công bố không đạt.
- `test` chuyển tiếp mã thoát pytest. `submit-check` trả 0 khi sẵn sàng và 1 khi thiếu tệp hoặc có vi phạm.
- `up`, `down`, `status` dùng profile Marquez, trả 0 hoặc 1. `init-report` và `clean` trả 0 khi xong. Tham số CLI sai trả 2.

## Tệp học viên sửa

- `.github/workflows/contracts.yml`
- `contracts/customers.odcs.yaml`
- `policy/orders_authz.rego`
- `starter/contract_ci.py`
- `starter/gates.py`
- `starter/governance.py`
- `starter/lineage.py`
- `starter/quality.py`
- `starter/sql/orders_agent.sql`
- `starter/sql/quality.sql`
- `stretch/README.md`
- `stretch/dcc_parity.py`
- `stretch/draft_contract.py`
- `stretch/draft_review.py`
- `stretch/erasure.py`
- `stretch/escalation.py`
- `stretch/gx_suite.py`
- `stretch/orchestrated_lineage.py`
- `stretch/quality_metrics.py`
- `stretch/replay_lineage.py`
- `stretch/retention.py`
- `stretch/training_gate.py`
- `stretch/training_lineage.py`
- `stretch/unit_drift.py`
- `stretch/volume.py`

Tệp trong `tests/` và `lib/` là tệp frozen.
