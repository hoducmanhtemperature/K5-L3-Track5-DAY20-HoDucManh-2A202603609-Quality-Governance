# Dữ liệu tổng hợp

Seed tích hợp mặc định là `20`. Lệnh `python data/generate.py --seed 20 --out .work/regen` tạo lại năm tệp trong `data/integration/`. Danh mục `SHA256SUMS` gồm dữ liệu tích hợp, fixture công khai và giá trị đối chiếu trong `expected/`.

`order_events.jsonl` chứa các lần nhận CDC. `payments_ledger.csv` và `order_status_snapshot.csv` là nguồn đối chứng theo khóa nguồn và theo cutoff. `customers.csv` chứa các trường tổng hợp với miền email `.invalid`. `gold_previous.csv` chứa bản công bố trước ngày cuối cùng. Dữ liệu và fixture phát hành theo [CC0-1.0](LICENSE).

Bộ corpus PII công khai dùng các mẫu câu từ bài Day 24 về xác nhận danh tính và tiếp nhận thông tin liên hệ. Các câu chuyển thể thay tên, giá trị và định dạng đầu vào bằng dữ liệu tổng hợp. Corpus bổ sung tình huống ghi chú giao hàng, hotline, mã đơn và mã tỉnh ngoài phạm vi.

Chế độ `--overlay none` sinh một bản trạng thái cuối mỗi đơn trước khi thêm replay. Bộ scale dùng 10.000 đơn, 14 ngày và 100 replay.
