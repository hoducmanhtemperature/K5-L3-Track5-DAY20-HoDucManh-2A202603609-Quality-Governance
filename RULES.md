# Quy định làm bài

Bài thực hiện cá nhân. Chỉ sửa các tệp trong [danh mục được phép](docs/CONTRACTS.md#tệp-học-viên-sửa) và phần viết trong `submission/`. Để chương trình sinh `results/`. Giữ nguyên `FROZEN.sha256` và các tệp có trong danh mục. Không đưa `.env`, cache, tệp DuckDB hoặc workspace tạm vào commit.

## Dùng AI

Có thể dùng AI để giải thích tài liệu, gợi ý cách gỡ lỗi, đề xuất test hoặc hỗ trợ soạn mã. Người nộp chịu trách nhiệm giải thích và kiểm chứng nội dung đưa vào commit. Trong `submission/REFLECTION.md`, ghi rõ AI được dùng để tra cứu và gỡ lỗi, để sinh mã hoặc văn bản, hay hoàn toàn không được dùng. Khi có dùng AI, ghi công cụ, phần đã dùng và cách kiểm tra. Chỉ dùng dữ liệu tổng hợp đã cấp trong lab.

## Điều kiện áp trần

Một vi phạm dưới đây làm tổng điểm tối đa 40 sau khi tính điểm theo rubric.

- Sửa tệp frozen, thay test hoặc fixture, hoặc mã hóa cứng đáp án theo fixture để vượt kiểm.
- Tạo số liệu, sửa kết quả bằng tay hoặc nộp run ID và bằng chứng không thể tái tạo từ commit.
- Để giá trị PII đầy đủ xuất hiện trong phản hồi agent, RunEvent hoặc audit.
- Cho agent đọc bảng gốc qua gateway, hoặc cho phép request đọc mà thiếu audit hay thiếu mã lý do.
- Đưa key hoặc thông tin xác thực vào commit.
