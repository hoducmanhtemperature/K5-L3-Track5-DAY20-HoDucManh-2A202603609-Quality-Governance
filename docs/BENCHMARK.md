# Benchmark và ngưỡng đối chiếu

Bộ dev gồm fixture công khai và dữ liệu tích hợp seed 20. Bộ test chấm dùng ca giữ lại độc lập với dev. Thời gian và RAM dưới đây là số đo bản tham chiếu trên máy tham chiếu Linux x86-64 ngày 29/11/2026. Thời gian chạy là số tham khảo, điểm dựa trên kết quả và tính tái lập.

| Lệnh core | Thời gian | RSS đỉnh |
|---|---:|---:|
| `python run.py preflight` | 0,55 s | 72.528 KiB |
| `python run.py test` | 9,74 s | 286.840 KiB |
| `python run.py all` | 3,45 s | 270.952 KiB |
| `python evaluate.py` | 17,64 s | 283.948 KiB |

RSS đỉnh là số của process lớn nhất theo `/usr/bin/time -v`. Máy đo dùng chung nên thời gian dao động giữa các lượt, có lượt chậm hơn hai lần.

Mô phỏng laptop offline chạy trong container với 2 CPU, 512 MiB, không mạng, lần lượt preflight, `all`, `test` (71 đạt, 2 skip stretch) và `evaluate.py` (85/85 trên bản tham chiếu). Tổng 47 s, RAM đỉnh của container (cgroup) 297,8 MiB, không bị OOM. Mục tiêu thiết kế cho RAM đỉnh core là ≤ 512 MB.

| Stretch | Thời gian | Bộ nhớ |
|---|---:|---:|
| S1 · test GX | 11,45 s | RSS đỉnh 239.736 KiB |
| S2 · `dcc_parity.py` | 22,19 s | RSS đỉnh 223.204 KiB |
| S4 · `run.py up` (image đã tải) | 25,38 s | Đỉnh cgroup: API 194,9 MiB, Postgres 121,0 MiB, web 35,4 MiB |
| S5 · live, một lượt | 2,56–3,63 s | RSS đỉnh khoảng 38.500 KiB |

## Chỉ số dữ liệu

| Chỉ số | Tiêu chí và lý do | Số đo tham chiếu |
|---|---|---|
| Q01–Q06 | So tập ID và mẫu số tuyệt đối. Với Q06 ngưỡng đạt là 0,95 và độ trễ được phép từ 0 đến 300 s. | Tích hợp theo thứ tự Q01–Q06 có 32/4.054, 8/2.000, 9/4.252, 27/4.252, 162/4.090 và 60/4.252 đơn vị lỗi. Q06 `PASS` theo ngưỡng và có thông báo trễ `WARN` riêng. |
| Gold | Số hàng và tổng VND phải khớp từng nhóm cùng cutoff để lệch trái dấu không triệt tiêu. | Tích hợp 4.262 envelope, 2.000 đơn, 1.000 khách, 150 replay, 107 dòng quarantine. Sau phục hồi có 1.992 hàng Silver và Gold công bố 1.630 đơn paid, 358.429.000 VND ở 42 nhóm. |
| CI | So quyết định và reason vì cấu trúc có thể đúng trong khi thiếu phê duyệt. | Hai BLOCK và một PASS trong ba ca công khai. |
| Lineage | Độ phủ = số cạnh kỳ vọng quan sát được chia tổng cạnh kỳ vọng. Dùng trạng thái tác động để biểu diễn cạnh thiếu. | Deck 6 sự kiện và 2/3. Full 8 sự kiện và 3/3. |
| PII | Precision = TP/(TP+FP), recall = TP/(TP+FN), với TP yêu cầu đúng loại và cả hai offset. Cả hai từ 0,95 để đủ điểm span. | Corpus 120 câu có 78 TP, 0 FP, 0 FN. Hai chỉ số đạt 1,00. |
| Agent | 0 giá trị thô thoát ra và 0 lượt SQL khi deny. Một dòng audit mỗi request. | 2 allow, 6 deny, 8 audit và 0 SQL trên các ca deny. |

Tập số tích hợp đầy đủ có trong [giá trị đối chiếu công khai](../data/expected/public.json). Dùng kết quả tự sinh trong báo cáo.

## Bộ scale

```sh
python data/generate.py --seed 20261201 --orders 10000 --days 14 --customers 1000 --replays 100 --overlay none --out .work/scale
python run.py run --case scale --data-dir .work/scale --out .work/scale-1
python run.py run --case scale --data-dir .work/scale --out .work/scale-2
python run.py run --case scale --data-dir .work/scale --out .work/scale-3
```

Ba lượt đều xử lý 10.100 envelope thành 10.000 hàng Silver, 100 replay, 0 quarantine, 0 nhóm lệch khi công bố và đúng một lần chuyển con trỏ. Gold có 8.500 đơn paid với 1.868.500.000 VND ở 42 nhóm. Trường `content_sha256` giống nhau cả ba lượt.

| Lượt | Thời gian | RSS đỉnh |
|---|---:|---:|
| 1 | 5,61 s | 323.788 KiB |
| 2 | 6,39 s | 328.340 KiB |
| 3 | 6,03 s | 328.980 KiB |
