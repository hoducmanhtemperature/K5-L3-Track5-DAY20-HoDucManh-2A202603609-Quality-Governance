# Nộp bài Day 20

1. Chạy `python run.py preflight`, `python run.py test`, `python run.py all` và `python evaluate.py` từ thư mục lab. Test của phần stretch chưa làm được báo `skipped` và không làm `test` thất bại.
2. Chạy `python run.py init-report`, rồi điền và lưu `submission/REPORT.md` và `submission/REFLECTION.md`. Dùng kết quả vừa sinh để dẫn bằng chứng. Lệnh init giữ tệp đã tồn tại.
3. Chạy `python run.py submit-check`. Kết quả `SẴN SÀNG NỘP (không phải điểm chính thức)` xác nhận các kiểm tra đóng gói đã đạt. Dòng `CẢNH BÁO` (chưa gắn commit, mã sửa sau lần chấm) không chặn nhưng cần xử lý trước khi nộp.
4. Chạy `python3 -m labkit` (Windows: `py -m labkit`). Lệnh kiểm hình thức: tệp frozen còn nguyên, không còn marker TODO của core, đủ tệp trong `results/`, báo cáo đã điền, không có key hay `.env` trong repo. Dòng `✗` là lỗi cần sửa, dòng `!` là cảnh báo. Kết quả `Sẵn sàng nộp.` không phải điểm.
5. Tạo repo **private** tên `K5-L3L4-Track2-DAY20-HoVaTen-MSSV-Quality-Governance`, đẩy mã và tệp nộp lên nhánh `main`, mời giảng viên với quyền đọc. Chạy `git rev-parse HEAD` và nộp URL repo cùng SHA 40 ký tự của commit cuối trên LMS.

| Nhóm | Đường dẫn |
|---|---|
| Mã | Các tệp đã làm theo danh mục [CONTRACTS](docs/CONTRACTS.md#tệp-học-viên-sửa) |
| Môi trường và chất lượng | `results/preflight.json`, `results/baseline.json`, `results/quality.json`, `results/gate.json`, `results/integration.json`, `results/quarantine.jsonl` |
| CI | `results/ci/summary.json`, `results/ci/results.xml` |
| Lineage | `events.jsonl`, `impact.json` và `graph.mmd` trong các thư mục `results/lineage/deck/` và `results/lineage/full/`. Giữ các tệp sinh kèm trong `results/lineage/`. |
| Quyền đọc và điểm công khai | `results/pii.json`, `results/access.json`, `results/audit.jsonl`, `results/score_public.json` |
| Phần viết | `submission/REPORT.md`, `submission/REFLECTION.md` |
| Stretch đã chọn | Bằng chứng tương ứng theo [STRETCH](docs/STRETCH.md) |

Hạn nộp là 48 giờ sau giờ kết thúc buổi học theo ICT (`Asia/Ho_Chi_Minh`, UTC+7). Ngày và giờ tuyệt đối lấy từ thông báo LMS của lớp. Trễ trừ 10 điểm với mỗi khoảng 24 giờ đã bắt đầu. Bài trễ được nhận tối đa 48 giờ.
