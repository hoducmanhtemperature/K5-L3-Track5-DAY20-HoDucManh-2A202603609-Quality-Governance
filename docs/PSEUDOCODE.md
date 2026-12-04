# Gợi ý khi bị kẹt

Đọc đầu vào và kiểu kết quả của từng hàm trước. Sau mỗi thay đổi, chạy test có tên sát nhất với điều kiện vừa xử lý.

## CP1 · Chất lượng

Với mỗi rule, viết ra một ví dụ về một đơn vị đủ điều kiện và một đơn vị lỗi. Liệt kê ID lỗi trước khi tính tỷ lệ. Trong Q01 và Q02, thử cả đối chứng có hàng với giá trị khác và đối chứng thiếu hàng. Ở Q04, xem cờ kiểu gốc trong `scope` trước khi dùng cột số sau chuyển đổi. Ở Q05, đếm nhóm lỗi theo khóa nguồn. Với Q06, kiểm ba điểm −1 s, 300 s và 301 s. Tách nhánh mẫu số rỗng khỏi nhánh tính tỷ lệ. So tỷ lệ tại đúng biên bằng phép nhân chéo. Cuối cùng chọn action theo mức nặng nhất.

## CP2 · Cổng công bố

```text
deduplicate:  với mỗi (khóa, nhóm) trong group_by_key(events), duyệt khóa theo thứ tự
                  sắp nhóm theo (ingest_ts, ingest_id)
                  nếu nhóm có hơn một payload: cách ly mọi ingest_id
                  ngược lại: giữ phần tử đầu, phần còn lại là replay
reconcile:    upstream_hold, số hàng Silver, nhóm lệch = compare_groups(...)
              trả HOLD theo thứ tự reason trong CONTRACTS; hết điều kiện chặn thì PUBLISH
```

Kiểm cấu trúc ngoài trước khi đọc trường lồng. Khi gom theo khóa nguồn, so các payload nghiệp vụ, rồi mới chọn đại diện cho replay. `Event.key` và `Event.payload` là tiện ích có sẵn. Xem thứ tự kiểm trước khi chọn hàng theo seq lớn nhất. Khi đối soát, phân biệt lỗi upstream, Silver rỗng và sai nhóm. Thử dịch 1 VND từ nhóm này sang nhóm khác để xem tổng lô có che sai lệch hay không. Harness quản lý transaction và con trỏ.

## CP3 · Hợp đồng

```text
contract_gate (sau phần cấp sẵn):
  nếu thay đổi cần major mà major không tăng:            BLOCK
  nếu version không tăng đủ mức (major/minor/patch):     BLOCK
  nếu major tăng:
      tập consumer đã duyệt = phê duyệt có đúng to_version và sha256 của candidate
      thiếu consumer bắt buộc:                           BLOCK
      migration không khớp:                              BLOCK
  chạy fixture_valid (migration chỉ truyền khi major):   BLOCK hoặc PASS
```

Lập tập tên cột mất, thêm và chung. Với cột chung, so kiểu, tính bắt buộc, miền và mô tả. So khóa chính riêng. Từ danh sách thay đổi, chọn mức bump mạnh nhất. Kiểm từng điều kiện có thể chặn theo thứ tự trong [CONTRACT_RULES](CONTRACT_RULES.md). Mỗi lần gặp BLOCK, xác định fixture đã chạy chưa. Trong workflow, viết rõ đường dẫn nào thuộc base và đường dẫn nào thuộc head.

## CP4 · Lineage

```text
build_run_event:  outputs chỉ có khi COMPLETE, mỗi output kèm column_lineage_facet
trace_impact:     gom event theo runId (chỉ runId trong run_ids)
                  giữ run có đúng START rồi COMPLETE (sắp theo eventTime), cùng job
                  với mỗi output, mỗi field, mỗi inputField: thêm ColumnEdge vào set
                  confirmed = reachable(origin, observed)
                  possible  = reachable(origin, observed | expected_edges)
                  với mỗi cột trong possible (trừ origin): gán mức và đường đi
```

Vẽ vòng đời của một job trước khi dựng event. Một output thành công mới mang ánh xạ cột. Nhóm event theo run ID thuộc batch, kiểm terminal rồi mới đưa cạnh vào tập quan sát. Duyệt một lượt chỉ trên cạnh quan sát và một lượt với cạnh kỳ vọng được bổ sung. Dùng tập đã thăm để tránh quay vòng. So tập quan sát với tập kỳ vọng khi tính coverage.

## CP5 · Quản trị

Tách nhận dạng toàn giá trị khỏi tìm span trong câu. Bảng định dạng ở [POLICY](POLICY.md#định-dạng-dữ-liệu-định-danh). Với span, dùng lookbehind `(?<!...)` và lookahead `(?!...)` quanh mẫu, gộp ba mẫu bằng named group và `re.finditer` để không chồng lấp. Tự thử mã nghiệp vụ, hotline và số tiền trước khi đo precision và recall. So offset cuối loại trừ với fixture. Đặt nhãn từ ý nghĩa cột và kết quả lấy mẫu. Với PDP, viết ca từ chối cho từng lý do rồi thêm ca cho phép. Với PEP, theo dõi số lần gọi ở nhánh deny. Chỉ lấy projection cần thiết và bind vùng được cấp trong Decision.

## S1–S14 · Stretch

- S1 và S2 cần hai kết quả độc lập để so parity. Bắt đầu từ fixture nhỏ, rồi đối chiếu trường hợp công cụ bên ngoài chỉ xác nhận được một phần điều kiện.
- S3 thử cùng một input trên PDP Python và Rego. S4 xác thực file RunEvent trước khi POST và so run ID ở API với JSONL.
- S5 tách bước sinh bản nháp khỏi bước so schema. Giữ bản nháp và kết quả rà soát để kiểm lại.
- S6 so các cửa sổ có baseline tương đương. Freshness lấy hiệu hai mốc có múi giờ, đúng bằng ngưỡng vẫn đạt. Dải nền dùng trung bình và độ lệch chuẩn mẫu của lịch sử cùng khung giờ, chỉ cảnh báo theo hướng được theo dõi. Distribution đổi số hàng mỗi trạng thái thành tỷ trọng rồi dùng lại dải nền theo cả hai hướng. SLO so tỷ lệ tốt với mục tiêu bằng phân số và tính phần ngân sách lỗi còn lại. S7 so mốc UTC và đếm tập split của mỗi đơn. S8 duyệt dẫn xuất với tập đã thăm, rồi xét owner và legal hold của từng tài sản.
- S9 đọc `unit` từ `customProperties`, so theo tên cột, rồi so trung vị quan sát với trung vị nền. S10 đếm vai trò A trước, tra hàng escalation theo severity, cộng phút phản hồi vào mốc UTC và giao tập cột sự cố với cột của từng consumer.
- S11 tính runId DAG trước, dựng một facet parent dùng chung cho mọi task rồi phát sự kiện theo thứ tự; dừng ở task lỗi. Khi suy đồ thị, chỉ lấy task COMPLETE cùng một parent runId và giao tập output của task trước với input của task sau.
- S12 kiểm quyết định cổng trước mọi thứ khác. Mọi tag MLflow là chuỗi; digest cắt 16 ký tự vì cột digest của MLflow ngắn. Facet tùy biến cần `_producer` và `_schemaURL` riêng.
- S13 dựng danh sách họ metric, mỗi họ một cặp HELP/TYPE rồi các mẫu đã sắp. Viết hàm thoát nhãn riêng và thử với giá trị có dấu nháy.
- S14 đổi đơn vị sang ngày qua bảng tra, ném lỗi với đơn vị lạ. Với hồ sơ vi phạm, so hạn với mốc tròn 5 năm sau ngày khắc phục. Đếm ngày làm việc bằng vòng lặp từng ngày, bỏ thứ Bảy, Chủ nhật và ngày nghỉ.

[Xem lệnh và đầu ra stretch](STRETCH.md)
