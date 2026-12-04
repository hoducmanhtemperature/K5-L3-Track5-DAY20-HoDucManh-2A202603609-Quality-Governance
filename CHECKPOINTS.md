# Mốc kiểm tra

Thời lượng là kế hoạch, tổng 210 phút gồm 120 phút trên lớp (CP1–CP3 và 20 phút hỗ trợ) và 90 phút sau lớp (CP4–CP6). Thời gian pilot từ starter là `CHƯA ĐO`. Mỗi tệp starter đã cấp một phần khung; docstring và [CONTRACTS](docs/CONTRACTS.md#giá-trị-và-định-dạng-kết-quả) nêu giá trị trả về.

| Mốc và thời lượng | Cần làm | Sản phẩm | Cần hiểu | Tự kiểm tra | Commit gợi ý |
|---|---|---|---|---|---|
| CP0 · trước buổi | Cài gói, preflight, chạy baseline. | `results/{preflight,baseline}.json` | At-least-once có thể đếm lặp tiền. Ch1 s3–s8. | `python run.py preflight` và `python run.py baseline` trả 0. Baseline ghi 480.000 VND. | `CP0: ghi baseline` |
| CP1 · 25 phút | Viết 6 phép kiểm trên scope và tổng hợp action. | SQL, Python và `results/quality.json` từ CP6 | Grain, nguồn đối chứng, mẫu số rỗng. Ch2–Ch3 s9–s31. | `python run.py check CP1` in `ĐẠT CP1`. Ca sạch 6 PASS, ca chẩn đoán đúng ID. | `CP1: đo chất lượng theo scope` |
| CP2 · 40 phút | Kiểm envelope, replay, xung đột và đối soát. | `results/gate.json`, `results/quarantine.jsonl` từ CP6 | Con trỏ giữ bản trước khi có chênh lệch. Ch1 s3–s8, Ch4 s32–s44. | `python run.py check CP2` đạt. `python run.py run --case hold --out .work/cp2-hold` trả 2, JSON giữ `gold-prev`. | `CP2: kiểm ba cổng` |
| CP3 · 35 phút | So hợp đồng và hoàn thiện bước CI. | Workflow, `summary.json` và `results.xml` | Phê duyệt gắn vào tệp candidate cụ thể. Ch4 s32–s44, Ch6 s59–s66, s95. | `python run.py check CP3` đạt. `python run.py ci-matrix --out .work/ci` trả 0, kết luận BLOCK, BLOCK, PASS. | `CP3: chặn thay đổi không tương thích` |
| CP4 · sau lớp 30 phút | Lắp sự kiện và tính tác động. | `results/lineage/{deck,full,hold}/` từ CP6 | Cạnh thiếu dẫn đến bất định, run lỗi không tạo cạnh. Ch5 s45–s58, Ch7 s75–s82, s96. | `python run.py check CP4` đạt. Deck 2/3, full 3/3 và facet từ manifest đúng. | `CP4: ghi và truy lineage` |
| CP5 · sau lớp 40 phút | Phân loại, che, lọc vùng và kiểm quyền. | Nhãn, view, `results/{pii.json,access.json,audit.jsonl}` từ CP6 | Principal tin cậy và nhật ký quyết định. Ch7 s67–s82, s97. | `python run.py check CP5` đạt. 2 allow, 6 deny và 0 SQL khi deny. | `CP5: thực thi quyền đọc theo vùng` |
| CP6 · sau lớp 20 phút | Chạy lại và viết báo cáo. | `results/score_public.json` cùng hai tệp `submission/` | Kết quả gắn với commit nộp. s94–s98. | `python run.py all`, `python evaluate.py`, `python run.py submit-check` trả 0. | `CP6: hoàn tất bằng chứng` |

Khi bị chậm, ưu tiên CP1 → CP2 → CP3 → CP5 → CP4. Có thể dừng một mốc và dùng fixture riêng của mốc tiếp theo. Mọi tệp trong `results/` phải do chương trình sinh. Phép chấm chạy lại mã từ commit nộp.
