# Chuẩn bị môi trường

Thực hiện ngoài giờ học. Dùng Python 3.12 và uv 0.13.10. Trên Windows dùng PowerShell hoặc WSL2, ưu tiên clone trong hệ tệp Linux nếu chạy S4.

1. Cài `uv` 0.13.10 và Python 3.12, rồi clone repo.

   ```sh
   # macOS, Linux, WSL2
   curl -LsSf https://astral.sh/uv/0.13.10/install.sh | sh
   # Windows PowerShell
   powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/0.13.10/install.ps1 | iex"

   uv python install 3.12
   git clone https://github.com/VinUni-AI20k/K5-L3L4-Track2-Day20-Quality-Governance-Student.git
   cd K5-L3L4-Track2-Day20-Quality-Governance-Student
   ```

   Mở shell mới nếu lệnh `uv` chưa có trong `PATH`. Địa chỉ repo lấy theo thông báo của lớp nếu khác.
2. Kiểm `uv --version`. Cài gói core và nhóm test. `uv` chọn Python 3.12 theo `.python-version`; sau khi kích hoạt venv, `python --version` cần trả 3.12.x.

   ```sh
   uv sync --locked
   source .venv/bin/activate
   ```

   PowerShell kích hoạt bằng `.\.venv\Scripts\Activate.ps1`. Có thể dùng .venv/bin/python trên macOS/Linux hoặc .venv\Scripts\python.exe trên Windows khi shell chặn script kích hoạt.

3. Nếu dùng pip, cài runtime khóa hash, sau đó cài hai công cụ test ghim phiên bản. Lệnh đầu dùng bản Python 3.12 đã cài (`python3.12` trên macOS/Linux, `py -3.12` trên Windows). Trên PowerShell dùng lệnh kích hoạt ở bước trước.

   ```sh
   python3.12 -m venv .venv
   source .venv/bin/activate
   python -m pip install --require-hashes -r requirements.lock
   python -m pip install pytest==8.4.2 pytest-timeout==2.4.0
   ```

4. Chạy `python run.py preflight`. Kết quả đạt in `OK` kèm phiên bản gói và ghi `results/preflight.json`. Chạy `python run.py baseline` để hoàn thành [CP0](GUIDE.md#cp0--quan-sát-baseline).

## Cách khác: chạy trong Docker

Nếu không muốn cài uv và Python lên máy, dùng image của lab. Image dựng từ `Dockerfile` ở gốc repo và có sẵn:

- Python 3.12 và uv 0.13.10;
- toàn bộ gói theo `uv.lock`, kể cả extra `gx` và `obs`;
- OPA 1.23.0 cho S3, đã kiểm SHA-256;
- datacontract-cli 1.2.12 tải sẵn cho S2, nên S2 chạy được cả khi không có mạng.

Code không nằm trong image. Compose gắn thư mục repo vào `/lab`, nên file sửa trên máy hiện ngay trong container và kết quả ghi thẳng vào `results/` trên máy. Cần Docker Desktop hoặc Docker Engine có Compose v2. Image khoảng 570 MB. Lần build đầu cần mạng.

```sh
docker compose build lab
docker compose run --rm lab python check_setup.py    # in "Sẵn sàng"
docker compose run --rm lab python run.py baseline
docker compose run --rm lab python run.py test
docker compose run --rm lab python run.py all
docker compose run --rm lab python evaluate.py
```

- Service `lab` thuộc profile `lab`, nên `python run.py up` không dựng nó.
- Container chạy với uid:gid 1000:1000. Trên Linux, nếu uid của bạn khác thì đặt `LAB_UID=$(id -u) LAB_GID=$(id -g)` trước lệnh `docker compose`, để file trong `results/` thuộc về bạn.
- Mở shell trong container bằng `docker compose run --rm lab bash`.

S4 trong Docker chạy theo ba bước:

```sh
POSTGRES_PASSWORD=$(openssl rand -hex 16) docker compose --profile marquez up -d --wait
docker compose run --rm lab python -m pytest -m docker tests/stretch/test_s4_marquez.py -q
docker compose --profile marquez down -v
```

Container gọi Marquez qua mạng nội bộ của compose (`LAB_MARQUEZ_URL=http://api:5000`), không qua cổng 29201.

## Dung lượng chuẩn bị

| Thành phần | Core | Tùy chọn |
|---|---|---|
| Venv | 80 MB (đo trên Linux x86-64) | Extra GX nâng venv lên 344 MB |
| Dữ liệu và mô hình | Dataset cấp sẵn, không tải trọng số mô hình | S5 mock dùng fixture có sẵn |
| Image | 0 image | S4 dùng ba image tổng khoảng 646 MB theo `docker image inspect`, ba container có tổng giới hạn 1.664 MiB. Khuyến nghị cấp 3 GB cho Docker Desktop nếu dùng S4. |

Số ở bảng đo ngày 29/11/2026 trên Linux x86-64; nền tảng khác có thể chênh lệch. Xem [BENCHMARK](BENCHMARK.md) cho số đo RAM khi chạy.

## Windows: UTF-8

`run.py` và `evaluate.py` tự chạy lại ở chế độ UTF-8. Khi gọi trực tiếp `pytest` hoặc script khác trong PowerShell, đặt biến sau trước:

```powershell
$env:PYTHONUTF8 = "1"
```
