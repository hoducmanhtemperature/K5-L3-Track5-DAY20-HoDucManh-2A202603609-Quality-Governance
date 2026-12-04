# Truy vết dữ liệu

RunEvent mô tả một lần chạy với `run.runId`, `job`, `eventTime`, `producer`, `schemaURL`, `inputs` và `outputs`. Dùng serializer trong `lib/runevent.py`. Schema RunEvent 2-0-2 và facet ColumnLineageDatasetFacet 1-2-0 được cấp cục bộ để kiểm offline. [Nguồn schema](../schemas/NOTICE.md)

## CP4 · Ghi sự kiện

1. Dùng run ID do harness truyền và mốc thời gian UTC dạng RFC 3339. Phát `START` rồi đúng một `COMPLETE` hoặc `FAIL`.
2. Khi hoàn thành, gắn cạnh cấp cột vào `outputs[].facets.columnLineage.fields`. Mỗi `inputFields[]` có namespace, tên dataset và tên trường.
3. Nếu Gold giữ bản trước, phát `FAIL` và để output Gold rỗng. Dùng run ID của `normalize_orders` cho `_ol_run_id` trên Silver.
4. Trên input Bronze của `normalize_orders`, facet `version` phản ánh manifest Day 19. Ví dụ `delta:14`. Nếu không có version, bỏ facet tương ứng.

## CP4 · Đọc độ phủ

Chạy `python run.py check CP4`. Sau `python run.py all`, đối chiếu `events.jsonl` với `impact.json` và `graph.mmd`. Đồ thị chỉ đưa cạnh quan sát được từ run hoàn thành của batch. Manifest cạnh kỳ vọng cho biết còn thiếu tín hiệu nào.

Trong ca deck, quan sát 2/3 cạnh. Đường từ `source.orders/status` tới view là `POSSIBLE_IMPACT`. Truy từ `bronze.order_events/after.status` vẫn ra `CONFIRMED_IMPACT` vì hai cạnh sau đã được ghi nhận. Ca full bổ sung sự kiện ingest để đạt 3/3 và xác nhận đường từ nguồn. Đọc Ch5 s45–s58 và Ch7 s75–s82.
