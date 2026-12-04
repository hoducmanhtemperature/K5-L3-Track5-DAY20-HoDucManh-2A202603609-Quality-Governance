# Hướng dẫn thực hành

Chạy lệnh từ thư mục có `run.py` trong môi trường đã kích hoạt. Mỗi `check CPn` dùng fixture riêng. Tệp bằng chứng chính thức được tổng hợp ở CP6. Xem [mốc và điều kiện đạt](../CHECKPOINTS.md) để chốt từng phần.

## Khác biệt giữa slide và lab

Slide trình bày khái niệm và ví dụ rút gọn. Khi hai bên khác nhau, lệnh, tên và ngưỡng trong repo là chuẩn của bài.

| Slide | Slide trình bày | Lab thực hiện |
|---|---|---|
| s12, s13 | Tỉ lệ chỉ tính cặp ghép được, báo riêng phần thiếu đối chứng; ghép theo `order_id` | Q01, Q02 tính thiếu đối chứng là vi phạm trong mẫu số, vì dữ liệu chưa đối chứng được thì chưa được công bố. Q01 ghép ledger theo `(order_id, source_seq)`, Q02 ghép snapshot theo `(order_id, cutoff_utc)`, vì một đơn có nhiều lần nhận và nhiều mốc chốt |
| s14 | Completeness trên `status` | Q03 kiểm `customer_id` |
| s15 | Validity là `amount_vnd < 0` | Q04 kiểm thêm kiểu nguyên, NULL và miền `status` |
| s17 | Timeliness tính bằng `received_at − event_at` | Envelope gọi thời điểm nhận là `ingest_ts`, nên Q06 tính `ingest_ts − event_at` |
| s21 | Sự kiện đến muộn quá 1 % thì cảnh báo | Q06 đạt khi ít nhất 95 % đúng hạn; sự kiện muộn được ghi riêng ở `late_receipt_notice` |
| s28 | dbt `accepted_values` với `[pending, paid, cancelled]` | Miền `status` của hợp đồng có thêm `refunded` ([CONTRACTS](CONTRACTS.md)). Chép miền từ slide sẽ đánh dấu sai đơn hoàn tiền ở Q04. Từ dbt 1.10.5, tham số của test đặt dưới khóa `arguments` |
| s45–s58 | Freshness 15 phút của bảng đã công bố; volume và distribution so với dải nền học từ lịch sử; SLO 99 % | Q06 là hạn 300 s cho từng lần nhận, khác freshness của bảng. Bốn tín hiệu của slide nằm ở S6: `freshness_check`, `baseline_band` (trung bình ± 3 độ lệch chuẩn, như `volume_anomalies` của Elementary), `distribution_check` và `slo_check`, dùng đúng số liệu s48, s50, s54 |
| s72 | Package `orders.authz`, input phẳng `input.role`, `input.view_region`, trả `allow` | Package `orders_authz`, input `{principal, request}`. Rego trả cả `allow` và `reason` theo thứ tự mã trong [POLICY](POLICY.md); vùng lấy từ registry, không lấy từ request |
| s94–s98 | Presidio, OPA, Marquez, `datacontract`, Qwen3 là đường thực hành; kế hoạch 60/60/45/45 phút; nộp ảnh đồ thị | Core dùng regex, PDP Python, RunEvent JSONL và `contract_gate`; OPA là S3, Marquez là S4, `datacontract` là S2, bản nháp bằng LLM là S5 (mock, API, hoặc Qwen3-1.7B cục bộ qua Ollama); nộp `graph.mmd` và `impact.json`; thời lượng theo [CHECKPOINTS](../CHECKPOINTS.md). Presidio không cài vào lab, xem ghi chú ở [ECOSYSTEM](ECOSYSTEM.md#ghi-chú-ngoài-lab) |

## CP0 · Quan sát baseline

Chạy hai lệnh sau và mở `results/baseline.json`.

```sh
python run.py preflight
python run.py baseline
```

Preflight in `OK`. Baseline có `gold_O1042_vnd = 480000` và mô tả rủi ro đọc thẳng bảng khách. Đối chiếu hai lần nhận seq 42 trong `tests/fixtures/o1042/order_events.jsonl`. Kafka có thể giao lại sau khi consumer xử lý nhưng chưa xác nhận offset, làm tổng doanh thu bị đếm lặp. Đọc Ch1 s3–s8.

## CP1 · Đo sáu chiều chất lượng

1. Đọc `contracts/quality_rules.yaml` và fixture `tests/fixtures/cp1/`. Xác định đơn vị đo và nguồn đối chứng cho mỗi rule.
2. Thay placeholder trong `starter/sql/quality.sql` bằng các truy vấn một cột `unit_id`. Giữ các tiêu đề Q01–Q06. Bỏ marker TODO khi đã cài rule tương ứng.
3. Hoàn thiện `summarize_rule` và `decide_action` trong `starter/quality.py`. Chạy `python run.py check CP1`.

Ca sạch có sáu PASS. Ca chẩn đoán có tỷ số lỗi 2/3, 2/3, 2/3, 3/4, 1/2 và 1/20 theo thứ tự. Mốc 300 s đạt, 301 s lỗi và độ trễ âm (nhận trước khi phát sinh) cũng lỗi. Bảng điều kiện của từng rule ở [CONTRACTS](CONTRACTS.md#quy-tắc-q01q06). Mẫu số 0 có outcome `NO_DATA`. Phép đối chứng giữ được cả lỗi thiếu bản ghi ở phía tham chiếu. Nhờ vậy, một số tiền đúng kiểu nhưng khác ledger vẫn ngăn được công bố sai. Đọc Ch2 s9–s19 và Ch3 s20–s31, rồi tra phần CP1 trong [PSEUDOCODE](PSEUDOCODE.md#cp1--chất-lượng).

## CP2 · Giữ hoặc công bố Gold

1. Cài `validate_envelope`, `deduplicate` và `reconcile` trong `starter/gates.py`. Xem cấu trúc Event và các helper đối soát được import sẵn.
2. Chạy các ca dưới đây. Dùng hai thư mục riêng để so bằng chứng của hold và fixture.

```sh
python run.py check CP2
python run.py run --case hold --out .work/cp2-hold
python run.py run --case fixture --out .work/cp2-fixture
```

Lệnh hold chủ động trả mã 2. Trong `.work/cp2-hold/gate.json`, ứng viên 700.000 VND giữ `gold-prev` trị giá 220.000 VND. Silver giữ O-1042 ở 240.000 VND, còn ứng viên ngây thơ tính 480.000 VND cho đơn này. Lệnh fixture trả 0, ghi ứng viên đúng 460.000 VND và chuyển sang `gold-c0200`. So từng nhóm để phát hiện chênh lệch triệt tiêu ở tổng lô. Cách ly cả nhóm khi hai payload cùng seq khác nhau giúp tránh chọn nhầm một phiên bản như thể chỉ có replay. Đọc Ch1 s3–s8 và Ch4 s32–s44. [Gợi ý CP2](PSEUDOCODE.md#cp2--cổng-công-bố)

## CP3 · Kiểm hợp đồng trong CI

1. So `contracts/orders.odcs.yaml` với hai candidate trong `tests/fixtures/cp3/`. Hoàn thiện ba hàm trong `starter/contract_ci.py`, theo thứ tự phân loại, bump, gate.
2. Điền bước `run` trong `.github/workflows/contracts.yml`. Lấy CLI, lock, hợp đồng hiện hành, ownership và registry từ base. Chỉ đọc từ head ba tệp `../head/contracts/orders.odcs.yaml`, `../head/tests/fixtures/cp3/status_migration.json` và `../head/tests/fixtures/cp3/orders_v2.jsonl`.
3. Chạy ma trận. Mở `summary.json` và `results.xml` trong thư mục đầu ra.

```sh
python run.py check CP3
python run.py ci-matrix --out .work/ci
```

Ma trận trả 0 khi kết quả khớp. Minor đổi tên bị `BREAKING_REQUIRES_MAJOR`, major thiếu duyệt bị `MISSING_CONSUMER_APPROVAL` và major đã duyệt đạt `MIGRATION_VERIFIED`. JUnit có ba testcase và hai failure theo thiết kế. Kiểm SHA-256 của đúng candidate để một phê duyệt cũ không hợp thức hóa bản sửa sau đó. Kiểm fixture sau khi các điều kiện trước đã qua để xác nhận consumer chạy được với schema mới. Đọc Ch4 s32–s44, Ch6 s59–s66 và B-M1 s95. [Quy tắc hợp đồng](CONTRACT_RULES.md)

## CP4 · Truy tác động cấp cột

1. Trong `starter/lineage.py`, lắp RunEvent bằng các helper trong `lib/runevent.py`. Xem input version từ fixture manifest Day 19.
2. Dựng đồ thị của batch, tính độ phủ và phân biệt đường quan sát với đường cần cạnh đăng ký. Chạy `python run.py check CP4`.
3. Sau khi chạy `all` ở CP6, mở các thư mục `results/lineage/deck/`, `full/` và `hold/` để đọc sự kiện, đồ thị và tác động.

Ca deck có 6 event, độ phủ 2/3 và `POSSIBLE_IMPACT` từ nguồn tới view. Ca full có 8 event, độ phủ 3/3 và `CONFIRMED_IMPACT`. Run giữ Gold ghi `FAIL` không có output Gold. Bỏ cạnh từ run thất bại giúp tránh điều tra một đầu ra chưa được tạo, còn báo độ phủ giúp tránh kết luận quá chắc khi thiếu sự kiện. Đọc Ch5 s45–s58, nhất là s53, Ch7 s75–s82 và B-M1 s96. [Định dạng lineage](LINEAGE.md)

## CP5 · Quyền đọc và dữ liệu định danh

1. Hoàn thiện detector, span và phân loại trong `starter/governance.py`. Điền nhãn ODCS theo danh mục cột và ngữ cảnh sử dụng.
2. Hoàn thiện view `starter/sql/orders_agent.sql`. Harness đưa ghi chú đã xử lý span vào view. Bộ đọc chỉ lấy projection công khai cho agent và ràng buộc vùng từ Decision.
3. Hoàn thiện PDP và PEP, rồi chạy `python run.py check CP5`. Ở CP6 đọc `results/pii.json`, `results/access.json` và `results/audit.jsonl`.

Kỳ vọng 2 allow, 6 deny, đúng 8 dòng audit và 0 truy vấn khi deny. Precision và recall đều cần đạt 0,95 để đủ điểm span. Ba lớp bảo vệ có vai trò khác nhau. View chỉ chọn các cột được phép, nên số điện thoại và CCCD trong cột riêng không ra ngoài. Phần thay span xử lý PII nằm trong ghi chú tự do. PEP lọc theo vùng của principal, không theo vùng request tự khai. Đọc Ch7 s67–s82, nhất là s72–s73, và B-M1 s97. [Ranh giới chính sách](POLICY.md)

## CP6 · Tái tạo bằng chứng

```sh
python run.py preflight
python run.py all
python evaluate.py
python run.py init-report
```

Điền hai tệp trong `submission/`, dẫn đúng ID và tệp kết quả vừa sinh. Chạy `python run.py submit-check`. Khi đạt, CLI in `SẴN SÀNG NỘP (không phải điểm chính thức)`. Giữ commit tái tạo được để người chấm phân biệt bằng chứng của build hiện tại với kết quả cũ. Đọc B-M1 s94–s98 và [quy trình nộp](../SUBMISSION.md).
