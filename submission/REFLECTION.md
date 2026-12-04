# Phản tư kỹ thuật

| Nội dung | Ghi nhận |
|---|---|
| Một quyết định kỹ thuật đã đổi sau phép kiểm. Ghi tên phép kiểm và thay đổi. | `test_spans_precision_recall_public` ban đầu hụt các span điện thoại có dấu chấm kết câu. Tôi sửa ranh giới regex để chấp nhận dấu câu kết thúc nhưng vẫn từ chối span điện thoại bị cắt trước dấu phân cách và chữ số tiếp theo; CP5 đạt 78/78 span. |
| Một giới hạn còn lại và tình huống ảnh hưởng đến kết quả. | Bộ starter ban đầu thiếu `AGENTS.md` và có `RULES.md` sai hash; đã khôi phục đúng hai tệp theo bản upstream khớp `FROZEN.sha256`, sau đó R6 đạt 3/3. Thư mục vẫn chưa có metadata Git, nên chưa thể gắn bằng chứng với commit cuối hoặc tạo link repo nộp. |
| Mức dùng AI theo RULES, công cụ và phần đã dùng nếu có, cùng cách tự kiểm. | Có dùng Codex để đọc hướng dẫn, triển khai CP1–CP5 và soạn bản nháp báo cáo/phản tư. Tôi tự kiểm bằng `python run.py check CP1`–`CP5`, `python run.py test`, `python run.py all`, `python evaluate.py` và đối chiếu ID/số liệu trong `results/`; toàn bộ 85 assertion của evaluator đạt, bộ test có 88 đạt, 26 skip và 2 deselect. |
