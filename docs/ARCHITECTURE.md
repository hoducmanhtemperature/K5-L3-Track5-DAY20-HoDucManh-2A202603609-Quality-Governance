# Kiến trúc công bố

![Luồng dữ liệu và checkpoint](assets/lab-map.svg)

1. Bronze tiếp nhận envelope CDC. Bản sai cấu trúc đi vào bảng cách ly (quarantine) với `rule_id`, `run_id`, `batch_id`, `ingest_id`, `code` và `raw_ref`.
2. Silver kiểm xung đột theo khóa nguồn, xử lý replay và chọn phiên bản theo luật Day 19. Phép đo CP1 lấy scope theo từng rule và đối chứng với ledger hoặc snapshot khi cần.
3. Gold so ứng viên với Silver ở cùng cutoff UTC, trong khoảng nửa mở `[start, cutoff)`. So số hàng và tổng nguyên VND theo cutoff, ngày đơn, vùng và tiền tệ. `gold.snapshots` lưu bản bất biến. Harness chuyển `gold.current_snapshot` trong transaction khi quyết định là `PUBLISH`.
4. CI kiểm schema và phê duyệt trước khi merge. Lineage ghi vòng đời job và quan hệ cột. Gateway quyết định quyền đọc và ghi audit khi agent truy cập view.

Harness tạo một DuckDB mới cho mỗi lượt chạy và dùng các schema `silver`, `gold`, `quarantine`, `serving` và `audit` theo ca. Bronze được xử lý từ JSONL. Dữ liệu runtime nằm trong workspace tạm dưới `.work/`. Tệp bằng chứng xuất riêng vào `results/`.

## Ranh giới tin cậy

Gold lưu doanh thu tổng hợp. View agent lấy hàng Silver đã xử lý ghi chú để phục vụ theo vùng. Principal đến từ registry. Cấu hình tin cậy của contract gate đến từ base. Dữ liệu head và request đều cần kiểm trước khi sử dụng. [Hợp đồng](CONTRACTS.md), [chính sách](POLICY.md)
