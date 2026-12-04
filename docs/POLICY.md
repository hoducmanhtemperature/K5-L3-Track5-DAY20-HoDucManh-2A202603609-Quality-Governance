# Phạm vi thực thi chính sách

`decide` là điểm quyết định chính sách (PDP). `read_orders` là điểm thực thi (PEP). Principal được tra từ registry tin cậy. Quyết định cho phép gắn khu vực trong registry vào tham số SQL của view `serving.orders_agent`. Mỗi lần xử lý ghi một audit event có mã lý do.

Người vận hành giữ tệp DuckDB và quyền quản trị dữ liệu. Khi triển khai, tiến trình agent đi qua gateway, còn tệp nguồn, tệp DuckDB và quarantine cần quyền lưu trữ riêng. Cột chưa có nhãn được xem là `restricted`. Projection chỉ công bố các trường được liệt kê trong view.

Khi hoàn thiện CP5, phân biệt phát hiện PII theo mẫu với nhãn của cột trong hợp đồng. Muốn đo detector, đối chiếu span theo loại và cả hai offset. Muốn giảm quyền đọc, dùng nhãn, projection được phép và chính sách vùng ngay cả với giá trị detector không nhận ra.

Mã lý do xét theo thứ tự `UNKNOWN_PRINCIPAL`, `ROLE_DENIED`, `ACTION_DENIED`, `RESOURCE_DENIED`, `REGION_DENIED`, `ALLOW_REGION`. Khi deny, PEP trả danh sách rỗng với 0 lượt SQL. Xem `results/access.json` để kiểm số lượt và `results/audit.jsonl` để truy mã quyết định. Đọc Ch7 s67–s73 và B-M1 s97.

## Định dạng dữ liệu định danh

| Loại | Giá trị hợp lệ |
|---|---|
| `EMAIL` | `local@domain.tld`, tên miền có ít nhất một dấu chấm và đuôi từ 2 chữ cái. `local` không bắt đầu, kết thúc bằng dấu chấm và không có hai dấu chấm liền nhau; mỗi nhãn tên miền không bắt đầu, kết thúc bằng `-`. Mẫu cấp sẵn là `_EMAIL` trong `starter/governance.py` |
| `PHONE` | Bắt đầu bằng `0` hoặc `+84`, tiếp theo đúng 9 chữ số, chữ số đầu trong 9 chữ số này là 3, 5, 7, 8 hoặc 9. Giữa tiền tố và các chữ số cho phép tối đa một dấu cách, `.` hoặc `-` tại mỗi vị trí |
| `NATIONAL_ID` | Đúng 12 chữ số liền nhau, 3 chữ số đầu thuộc `lib.vn_codes.PROVINCE_CODES` |

- `detect_pii` xét toàn chuỗi sau khi bỏ khoảng trắng hai đầu. `None` hoặc giá trị không phải chuỗi cho `None`.
- `find_pii_spans` chỉ nhận match đứng độc lập: ký tự ngay trước không phải chữ, số, `_` hoặc `.` (email thêm `@`; điện thoại thêm `+`, `-`; CCCD thêm `-`), ký tự ngay sau không phải chữ, số hoặc `_` (email thêm `@`, `-`). Điện thoại và CCCD không được nối tiếp bằng dấu phân cách rồi chữ số. Dấu câu kết thúc câu được chấp nhận. Ví dụ `ORD-0909123456` và hotline `1900 6868` không phải PII.
- View che email theo dạng ký tự đầu, `***@`, tên miền: `nam@orders.invalid` thành `n***@orders.invalid`. Span trong `delivery_note` được thay bằng `[EMAIL]`, `[PHONE]`, `[NATIONAL_ID]` (harness thực hiện bằng `find_pii_spans`).

## Nhãn cột của `customers`

| Cột | Nhãn | Lý do |
|---|---|---|
| `full_name`, `email`, `phone`, `national_id` | `restricted` | Định danh trực tiếp một người |
| `customer_id` | `internal` | Mã nội bộ để nối bảng; vẫn liên kết được với cá nhân nên không công bố ra ngoài |
| `segment` | `internal` | Thuộc tính kinh doanh |
| `region` | `public` | Ba giá trị phân loại thô, dùng làm điều kiện lọc quyền |

`classify_columns` chỉ phân biệt theo mẫu dữ liệu: `restricted` khi tỉ lệ giá trị nhận dạng được đạt ngưỡng hoặc khi không có mẫu, ngược lại `internal`. Nhãn `public` và các cột như `full_name` được quyết định trong hợp đồng theo ý nghĩa cột, không theo detector.
