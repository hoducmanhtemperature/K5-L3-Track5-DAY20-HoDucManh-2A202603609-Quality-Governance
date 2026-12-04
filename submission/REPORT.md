# Báo cáo công bố orders

Trả lời năm câu R7 bằng kết quả của chính lần chạy đã nộp. Mỗi câu 3–6 câu văn, toàn báo cáo tối đa 2 trang. Nêu số đo hoặc ID, đường dẫn và cơ chế tạo kết quả.

Giữ các tiêu đề và viết câu trả lời ngay dưới dòng nguồn số liệu.

## R1 · Chất lượng và đối soát

Trên dữ liệu tích hợp, từng chiều có bao nhiêu đơn vị lỗi và action nào được áp dụng? Rule nào dùng `WARN` thay cho `HOLD`, và điều gì xảy ra nếu đổi mức? Vì sao Gold so theo nhóm? Dẫn chênh lệch O-1042.

Nguồn số liệu: `results/quality.json` (khóa `integration`), `results/integration.json`, `results/gate.json` (`hold.order_diffs`).

Trên tích hợp, Q01 lỗi 32/4.054 đơn vị và `HOLD`; Q02 8/2.000 và `HOLD`; Q03 9/4.252 và `QUARANTINE`; Q04 27/4.252 và `QUARANTINE`; Q05 162/4.090 và `WARN`; Q06 60/4.252 nhưng vẫn `PASS`, đồng thời `late_receipt_notice` là `WARN` (`results/quality.json`, `results/integration.json`). Q05 và Q06 có severity `WARN`; khi mẫu số rỗng chúng trả `WARN`, còn đổi severity sang `ERROR` sẽ làm `NO_DATA` thành `HOLD`. Gold so `row_count` và `amount_vnd` theo từng nhóm cutoff, ngày đơn UTC, vùng và tiền tệ để sai lệch hai nhóm không triệt tiêu ở tổng lô. Ở ca hold, O-1042 có 240.000 VND trong Silver nhưng ứng viên tính 480.000 VND; `GROUP_MISMATCH` giữ con trỏ tại `gold-prev` (`results/gate.json`).

## R2 · Nguồn đối chứng

Chỉ ra một đơn cụ thể bị Q01 bắt nhưng qua Q04. Vì sao validity chưa đủ để bảo đảm accuracy và hệ thật cần nguồn đối chứng gì?

Nguồn số liệu: `results/quarantine.jsonl` (dòng `rule_id` = `Q01`), `data/integration/order_events.jsonl` (đọc dòng theo `raw_ref`), `data/integration/payments_ledger.csv`.

`results/quarantine.jsonl` ghi Q01 tại `order_events.jsonl#L817`; dòng nguồn đó là O-00141/seq 2 với amount 261.500 VND, trong khi ledger ghi 261.000 VND. Số tiền nguồn vẫn là số nguyên không âm, trạng thái thuộc miền hợp lệ và `customer_id` có giá trị, nên qua Q04 dù sai đối chứng accuracy. Validity chỉ xác nhận hình dạng và miền giá trị, không chứng minh khoản tiền đã được thanh toán đúng. Hệ thật cần ledger thanh toán bất biến ghép theo `(order_id, source_seq)`, cùng thông tin settlement/refund từ nhà cung cấp để giải thích mọi chênh lệch.

## R3 · Hợp đồng và RACI

Giải thích ba kết quả bằng reason trong JUnit. Đề xuất version, thời gian giữ song song hai cột và người duyệt khi đổi `status` sang `order_status`. Ghi một dòng RACI từ ownership, có đúng một A. Nếu làm S2, đối chiếu với datacontract-cli.

Nguồn số liệu: `results/ci/results.xml`, `results/ci/summary.json`, `contracts/ownership.yaml`.

Trong `results/ci/summary.json` và `results/ci/results.xml`, đổi tên ở 1.5.0 bị `BLOCK / BREAKING_REQUIRES_MAJOR`; bản major thiếu duyệt bị `BLOCK / MISSING_CONSUMER_APPROVAL`; bản major có migration và fixture đạt là `PASS / MIGRATION_VERIFIED`. Đổi `status` thành `order_status` nên phát hành 2.0.0, giữ song song hai cột trong 60 ngày như một thời hạn migration đề xuất, rồi chỉ bỏ cột cũ sau khi cả ba consumer xác nhận đã chuyển. Registry yêu cầu `revenue_dashboard`, `cancel_training_set` và `orders_agent` duyệt đúng version cùng SHA-256 của candidate, còn `orders_owner` là người chịu trách nhiệm cuối. Một dòng RACI theo `contracts/ownership.yaml`: `orders_owner=A; orders_steward=R; platform_custodian=R; privacy_officer=C; ba consumer=C`.

## R4 · Lineage và độ phủ

Nêu run ID thật của `normalize_orders` và đường tới `serving.orders_agent/order_status`. Coverage 2/3 cho phép kết luận gì về view và cần sự kiện nào để xác nhận?

Nguồn số liệu: `results/lineage/deck/events.jsonl`, `results/lineage/deck/impact.json`, `results/lineage/full/impact.json`.

Run `normalize_orders` trong ca deck có ID `7924f02e-8cad-5692-bb04-7b3993fccb16`; đường cột tới view là `source.orders/status → bronze.order_events/after.status → silver.orders/status → serving.orders_agent/order_status` (`results/lineage/deck/events.jsonl`, `impact.json`). Coverage 2/3 cho phép xác nhận đường từ Bronze tới view, nhưng tác động bắt nguồn từ `source.orders/status` vẫn là `POSSIBLE_IMPACT` vì sự kiện ingest chưa ghi cạnh đầu. Cần cặp `START`/`COMPLETE` của `ingest_orders` với column-lineage mapping từ `source.orders/status` sang `bronze.order_events/after.status`. Khi có cạnh này, ca full đạt 3/3 và đánh dấu tác động từ nguồn là `CONFIRMED_IMPACT` (`results/lineage/full/impact.json`).

## R5 · Quyền đọc và lưu giữ

Đối chiếu một allow và một deny theo request ID. Nêu một ca detector báo nhầm hoặc bỏ sót, hoặc ghi rõ kết quả quan sát nếu không có lỗi. Nhãn hợp đồng bảo vệ gì khi detector bỏ sót? Dựa trên Luật 91/2025/QH15 và Nghị định 356/2025/NĐ-CP, trường nào cần bảo vệ, view đáp ứng đến đâu và đề xuất giữ quarantine bao lâu? Dẫn điều khoản theo [LEGAL_NOTES](../docs/LEGAL_NOTES.md).

Nguồn số liệu: `results/audit.jsonl`, `results/access.json`, `results/pii.json` (`errors`), `docs/LEGAL_NOTES.md`.

`req-01` được `ALLOW_REGION` cho NORTH, trả một hàng và chạy một truy vấn; `req-03` yêu cầu SOUTH từ principal NORTH nên bị `REGION_DENIED`, trả rỗng và chạy 0 SQL (`results/audit.jsonl`, `results/access.json`). Có đúng 8 dòng audit, gồm 2 allow và 6 deny; detector đạt 78 TP, 0 FP, 0 FN và không có lỗi trên corpus công khai (`results/pii.json`). Nhãn hợp đồng vẫn bảo vệ theo ý nghĩa cột nếu detector bỏ sót: tên, email, điện thoại và national ID là `restricted`, customer_id/segment là `internal`; view chỉ chiếu trường cần thiết, che email, và PEP lọc theo vùng đã tin cậy. Luật 91/2025/QH15 Điều 2 khoản 1, Điều 3 khoản 2–4 và Điều 14 khoản 1, 3 bao quát dữ liệu có thể nhận diện, mục đích, độ chính xác, lưu trữ phù hợp và biện pháp bảo vệ; Nghị định 356/2025/NĐ-CP Điều 3 khoản 1, 7, 11 nêu nhóm định danh cơ bản và thông tin liên kết được, còn Điều 9 khoản 2 điểm b–c yêu cầu chính sách lưu/xóa phù hợp. Theo đề xuất vận hành trong `docs/LEGAL_NOTES.md`, quarantine giữ tối đa 30 ngày để đối soát rồi xóa khi hết mục đích; hồ sơ sự cố thuộc Điều 29 khoản 1 và legal hold phải theo thời hạn riêng, không áp dụng máy móc mốc 30 ngày.
