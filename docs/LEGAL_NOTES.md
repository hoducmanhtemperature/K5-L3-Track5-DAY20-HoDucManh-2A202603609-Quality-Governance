# Căn cứ bảo vệ dữ liệu cá nhân

Luật 91/2025/QH15 và Nghị định 356/2025/NĐ-CP cùng có hiệu lực ngày 01/01/2026. Điều khoản dưới đây đã đối chiếu ngày 29/11/2026 (Điều 5, 9, 29 bổ sung ngày 03/12/2026) với Công báo và bản ký. [Hồ sơ Luật](https://vanban.chinhphu.vn/?docid=214590&pageid=27160), [Hồ sơ Nghị định](https://vanban.chinhphu.vn/?docid=216387&pageid=27160&typegroupid=4)

- **Luật 91/2025/QH15, Điều 2 khoản 1 và 11.** Dữ liệu có thể nhận diện một người cụ thể thuộc phạm vi dữ liệu cá nhân. Khử nhận dạng đòi hỏi dữ liệu sau xử lý không còn giúp nhận diện người đó. [Toàn văn Luật](https://congbao.cdnchinhphu.vn/CongBaoCP/VanBan/2025/6/45578/57730-1-2025971-97291-2025-qh15.pdf)
- **Luật 91/2025/QH15, Điều 3 khoản 2–4 và Điều 14 khoản 1, 3.** Xử lý đúng mục đích và phạm vi, bảo đảm độ chính xác, lưu trong thời gian phù hợp và áp dụng biện pháp bảo vệ. Xóa hoặc hủy an toàn khi có căn cứ, ví dụ khi hoàn thành mục đích xử lý. [Toàn văn Luật](https://congbao.cdnchinhphu.vn/CongBaoCP/VanBan/2025/6/45578/57730-1-2025971-97291-2025-qh15.pdf)
- **Nghị định 356/2025/NĐ-CP, Điều 3 khoản 1, 7 và 11.** Họ tên, số điện thoại và số định danh cá nhân nằm trong danh mục cơ bản. Xem xét cả thông tin liên kết được với người cụ thể theo khoản 11 và ngoại lệ thuộc danh mục Điều 4. [Bản ký Nghị định, trang 2–3](https://datafiles.chinhphu.vn/cpp/files/vbpq/2026/01/356-nd.signed.pdf)
- **Nghị định 356/2025/NĐ-CP, Điều 5 khoản 2–5.** Mọi yêu cầu của chủ thể dữ liệu được phản hồi trong 02 ngày làm việc. Thời hạn thực hiện: xem, chỉnh sửa, cung cấp 10 ngày; rút đồng ý, hạn chế, phản đối, yêu cầu biện pháp bảo vệ 15 ngày; xóa 20 ngày, hoặc 30 ngày khi phải yêu cầu bên xử lý hay bên thứ ba cùng xóa. Mỗi loại được gia hạn tối đa 01 lần, không quá số ngày tương ứng 10/15/20, kèm thông báo lý do. [Bản ký Nghị định](https://datafiles.chinhphu.vn/cpp/files/vbpq/2026/01/356-nd.signed.pdf)
- **Nghị định 356/2025/NĐ-CP, Điều 9 khoản 2 điểm b–c.** Xử lý dữ liệu lớn có dữ liệu cá nhân phải thu thập, lưu đúng phạm vi mục đích và có chính sách lưu trữ, xóa, hủy phù hợp. [Bản ký Nghị định](https://datafiles.chinhphu.vn/cpp/files/vbpq/2026/01/356-nd.signed.pdf)
- **Nghị định 356/2025/NĐ-CP, Điều 29 khoản 1.** Sự cố liên quan dữ liệu vị trí hoặc sinh trắc học: thông báo chủ thể trong 72 giờ kể từ khi phát hiện, báo cáo theo Điều 28 và lưu hồ sơ vi phạm tối thiểu 5 năm kể từ ngày khắc phục xong. [Bản ký Nghị định](https://datafiles.chinhphu.vn/cpp/files/vbpq/2026/01/356-nd.signed.pdf)

## Áp dụng trong bài

Dữ liệu trong lab được sinh tổng hợp. Khi áp dụng tình huống cho dữ liệu thật, phân tích họ tên, điện thoại, số định danh, email và khả năng nối `customer_id` với hồ sơ cá nhân. Nhãn ODCS thể hiện mức kiểm soát nội bộ của lab. View thu hẹp số cột và phạm vi theo vùng. Email đã che hoặc mã đơn vẫn có thể hỗ trợ liên kết với dữ liệu khác.

Đề xuất vận hành cho bài là giới hạn quarantine ở 30 ngày phục vụ đối soát và phát lại. Xóa sớm hơn khi hoàn thành mục đích, ghi lý do và người có thẩm quyền đối với ngoại lệ lưu giữ bắt buộc. Khi trả lời báo cáo, giải thích thời hạn theo mục đích, quyền và đường dẫn dữ liệu thực tế của bài làm. Đọc Ch7 s73 và s81–s82.

## Retention (S14)

S14 mô hình hóa ba lớp lưu giữ. Dữ liệu cá nhân phải có hạn lưu khai báo trong `slaProperties` của hợp đồng ODCS (property `retention`), thiếu hạn là vi phạm chính sách vì Luật 91 Điều 3 khoản 4 yêu cầu lưu trong thời gian phù hợp. Hồ sơ vi phạm không được xóa trước mốc 5 năm sau ngày khắc phục theo Điều 29. Dữ liệu tổng hợp không còn nhận diện được người cụ thể có thể giữ lâu hơn, với điều kiện đã kiểm chứng khử nhận dạng theo Luật 91 Điều 2 khoản 11. Legal hold chỉ hoãn việc xóa và cần ghi lý do cùng người phê duyệt.

Hạn DSAR trong S14 đơn giản hóa có chủ đích: tính theo UTC, ngày làm việc bỏ thứ Bảy, Chủ nhật và danh sách ngày nghỉ truyền vào, thời hạn thực hiện cộng theo ngày lịch. Văn bản không nói rõ "ngày" trong thời hạn thực hiện là ngày lịch hay ngày làm việc, và trường hợp xóa 30 ngày khi có bên thứ ba không có trong bài kiểm. Khi áp dụng thật, hỏi bộ phận pháp chế về cách đếm ngày. Ghi chú này không phải tư vấn pháp lý.

Tài liệu đã đối chiếu: bản Nghị định 356/2025/NĐ-CP (docx và pdf ký số) và Luật 91/2025/QH15 (pdf Công báo).
