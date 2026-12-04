# Quy tắc thay đổi hợp đồng

| Thay đổi | Kết luận | Bump tối thiểu |
|---|---|---|
| Mất cột, thêm cột bắt buộc, optional thành required | `BREAKING` | Major |
| Thu hẹp kiểu, miền enum hoặc thay đổi khóa chính | `BREAKING` | Major |
| Thêm cột optional, mở rộng enum hoặc `int → bigint` | `COMPATIBLE` | Minor |
| Mọi đổi kiểu khác `int → bigint`, ví dụ `string → integer` | `BREAKING` | Major |
| Required thành optional | `COMPATIBLE` | Minor |
| Đổi nhãn `classification` | `COMPATIBLE` | Minor |
| Chỉnh mô tả | `COMPATIBLE` | Patch |

Đổi tên `status` thành `order_status` ghi hai thay đổi. Cổng CI kiểm lần lượt hình dạng, version, phê duyệt, migration và fixture. Phê duyệt lấy từ base, bao phủ mọi consumer bắt buộc và gắn SHA-256 của chính tệp candidate.

## Thứ tự quyết định

| Điều kiện đầu tiên tìm thấy | Quyết định và reason |
|---|---|
| Hợp đồng sai hình dạng | `BLOCK / INVALID_CONTRACT` |
| Breaking và chưa tăng major | `BLOCK / BREAKING_REQUIRES_MAJOR` |
| Phiên bản không đạt mức bump còn lại | `BLOCK / VERSION_BUMP_TOO_SMALL` |
| Major thiếu một consumer bắt buộc hoặc registry không khớp phiên bản và digest | `BLOCK / MISSING_CONSUMER_APPROVAL` |
| Migration không khớp phiên bản hoặc alias | `BLOCK / MIGRATION_MISMATCH` |
| Fixture rỗng hoặc không qua schema và migration | `BLOCK / FIXTURE_FAILED` |
| Major đủ điều kiện và fixture đạt | `PASS / MIGRATION_VERIFIED` |

Candidate trùng base và giữ nguyên phiên bản cũng nhận `BLOCK / VERSION_BUMP_TOO_SMALL`. Vì vậy workflow của lab giới hạn trigger `pull_request` theo `paths` của `contracts/orders.odcs.yaml`; PR không sửa tệp này không chạy cổng. Repo vận hành thật cần liệt kê thêm mọi tệp ảnh hưởng tới hợp đồng, và không đặt job bị lọc theo `paths` làm required check mà không có đường báo đạt.

`python run.py ci-matrix --out .work/ci` thực hiện đủ ba tình huống B-M1. Với PR thử nghiệm, checkout base và head theo SHA riêng. Chạy CLI tin cậy từ base và xuất JUnit cả khi ca bị BLOCK. Liên hệ Ch4 s32–s44, Ch6 s59–s66 và s95.
