# Xử lý sự cố

| Triệu chứng | Kiểm tra và xử lý |
|---|---|
| Sai Python hoặc sai phiên bản uv | Xác nhận `python --version`, `uv --version` và đang đứng ở repo lab. Kích hoạt đúng venv hoặc dùng đường pip ở [SETUP](SETUP.md). |
| Thiếu pytest sau khi cài pip | Lock runtime không kèm nhóm dev. Cài hai gói test ghim như trong [SETUP](SETUP.md). |
| Hash dữ liệu hoặc frozen lệch | Xác định đường dẫn CLI báo. Khôi phục bản phát hành của tệp cấp sẵn, giữ mã ở allowlist. |
| `NotImplementedError: TODO CPn` | Mở hàm hoặc tệp được nêu rồi đọc checkpoint và [gợi ý](PSEUDOCODE.md). Với SQL, bỏ marker TODO sau khi thay truy vấn mẫu. |
| Q01 hoặc Q02 thiếu hàng lỗi | Kiểm khóa JOIN và hành vi khi đối chứng không có hàng. Đếm theo `unit_id` của scope. |
| `run --case hold` trả 2 | Mở `gate.json` và xác nhận giữ `gold-prev`. Mã 2 biểu thị `HOLD` trong lệnh này. |
| JUnit có hai failure | Kiểm lại reason trong `summary.json`. Hai ca BLOCK có chủ đích. `ci-matrix` vẫn cần trả 0. |
| Lineage deck thiếu cạnh đầu | Xem ca full để so sự kiện ingest. Đọc `impact.json` để phân biệt đường có thể tác động với đường đã xác nhận. |
| CP5 trả sai hàng dù PDP allow | Kiểm tên trường trong projection và vùng ràng buộc từ Decision ở PEP. Dùng số lần gọi SQL trong `access.json` để chẩn đoán. |
| Cổng 29201–29203 bận | Dừng project của chính lab nếu đang dùng, hoặc chọn `LAB_PORT_BASE` khác còn cả ba offset trống. |
| `submit-check` báo thiếu bằng chứng | Chạy lại theo thứ tự ở [SUBMISSION](../SUBMISSION.md). Điền hết ô trong hai tệp `submission/`. |
| S5 live báo `Lượt gọi LLM thất bại` | Kiểm key, số dư và chính sách dữ liệu (guardrail, ZDR) của tài khoản OpenRouter. Tài khoản bật ZDR có thể trả 404 cho model mặc định; đặt `LLM_MODEL=openai/gpt-4.1-nano` (model dự phòng không tự chuyển). Lượt lỗi vẫn ghi chi phí ước tính vào `llm_usage.jsonl`. |
| S1 hoặc S3 bị skip | Cài extra GX hoặc cung cấp binary OPA đúng phiên bản nếu chọn stretch. |

Dùng `python run.py clean` để dọn workspace và cache của lab. Lệnh giữ `results/` và `submission/`. Với S4, dùng `python run.py down` với cùng project và cổng như lúc khởi động.
