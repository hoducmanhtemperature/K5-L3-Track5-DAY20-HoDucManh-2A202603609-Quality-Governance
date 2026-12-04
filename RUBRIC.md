# Rubric Day 20

Điểm D đến từ lượt chạy lại mã trên dữ liệu độc lập với tệp kết quả đã nộp. Điểm J đến từ báo cáo R7.

<!-- rubric:start -->
| ID | Hạng mục | Điểm | Loại | Bằng chứng |
|---|---|---:|---|---|
| R1 | Q01–Q06 đúng đơn vị, ID và mẫu số (2 × 6). `NO_DATA`, severity và action (2). | 14 | D | `results/quality.json`, CP1 |
| R2 | Bronze (4), Silver replay (3) và xung đột (4), đối soát Gold (4), giữ con trỏ (2), công bố (1), tích hợp (2). | 20 | D | `results/gate.json`, `results/integration.json`, `results/quarantine.jsonl`, CP2 |
| R3 | Phân loại (7), minor, phê duyệt và fixture (2 × 3), JUnit và mã thoát (3), workflow dùng registry base (2). | 18 | D | `results/ci/{summary.json,results.xml}`, `.github/workflows/contracts.yml`, CP3 |
| R4 | Schema và lifecycle (3), `_ol_run_id` (1), facet version (1), `FAIL` khi hold (1), đường cột (3), độ phủ (2), hai mức tác động (2). | 13 | D | `results/lineage/{deck,full,hold}/`, CP4 |
| R5 | PII giá trị (2), span theo bậc (3), nhãn (1), PDP (4), lọc vùng (2), che dữ liệu (2), 0 SQL khi deny (1), audit (2). Trần R5 là 5 khi lộ PII thô hoặc đọc được bảng gốc. | 17 | D | `contracts/customers.odcs.yaml`, `results/{pii.json,access.json,audit.jsonl}`, CP5 |
| R6 | Tái tạo kết quả từ clone sạch, manifest frozen khớp, bản nộp sạch tệp cục bộ. | 3 | D | Lượt chạy lại `python run.py all` và `FROZEN.sha256` |
| R7 | Báo cáo 5 câu × 3 điểm. | 15 | J | `submission/REPORT.md` |
| Bonus | S1–S14 theo phần mở rộng. | +10 tối đa | D | [Bằng chứng stretch](docs/STRETCH.md) |
<!-- rubric:end -->

`final = min(100, core + bonus)` với `core = D + J`, D tối đa 85, J tối đa 15, bonus tối đa 10 và sàn 0. Điểm D tính theo tỷ lệ assertion đạt. R5 cho nửa số điểm span khi cả precision lẫn recall từ 0,85 và cho đủ khi cả hai từ 0,95. Các [điều kiện áp trần](RULES.md#điều-kiện-áp-trần) được xét sau khi tính điểm.

## Điểm J

| Mức | Điểm mỗi câu | Điều kiện |
|---|---:|---|
| Tốt (Strong) | 3 | Kết luận đúng, dẫn số đo hoặc ID và đường dẫn bằng chứng của chính bài làm, giải thích cơ chế. |
| Đạt (Adequate) | 2 | Kết luận đúng và có bằng chứng, còn thiếu giải thích cơ chế. |
| Một phần | 1 | Kết luận đúng nhưng chung chung, chưa có số hoặc ID. |
| Chưa đạt | 0 | Sai hoặc bỏ trống. |

Mỗi câu dài 3–6 câu văn, toàn báo cáo tối đa 2 trang.
