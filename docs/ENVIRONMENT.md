# Môi trường chạy

Các phiên bản sau đã chạy ngày 03/12/2026 trong image `lab` dựng cho `linux/amd64` (xem [SETUP](SETUP.md#cách-khác-chạy-trong-docker)). Trong lần chạy đó, core, evaluate, test stretch và bộ chấm đều đạt. Ghim phụ thuộc nằm trong `pyproject.toml`, `uv.lock`, các lock pip và `Dockerfile`.

| Thành phần | Phiên bản đã chạy |
|---|---|
| Python và uv | 3.12.16 và 0.13.10 |
| DuckDB, PyYAML, jsonschema | 2.0.1, 6.0.3, 4.26.0 |
| pytest và pytest-timeout | 8.4.2 và 2.4.0 |
| S1 · Great Expectations | 1.25.0 |
| S2 · datacontract-cli | 1.2.12, tải sẵn trong image |
| S3 · OPA | 1.23.0, Linux amd64 tĩnh, đã kiểm SHA-256 |
| S12, S13 · mlflow-skinny, prometheus-client | 3.18.0, 0.26.0 |
| S4 · Docker Engine và Compose | 29.7.2 và 5.4.0 (Docker Desktop) |
| S4 · Marquez API, web và Postgres | 0.51.1, 0.51.1 và 16.16 qua image 16-alpine. Digest trong `compose.yaml`. |

Image amd64 chạy giả lập x86-64 trên máy Apple Silicon. Ba container Marquez chạy bản arm64 gốc của máy. Image `linux/arm64` cũng đã chạy đạt với cùng các phiên bản. Số đo thời gian và RAM trong [BENCHMARK](BENCHMARK.md) vẫn là số đo chạy thẳng trên Linux x86-64 ngày 29/11/2026, với datacontract-cli 1.2.11 và OPA 1.4.2. Không đo lại trong lần này, vì giả lập làm sai lệch số đo.

Runtime chấp nhận Python 3.11–3.13, chọn 3.12 để tái hiện phép đo. Core dùng một process Python với DuckDB nhúng, cấu hình DuckDB 2 thread và `memory_limit=256MB`.

## Biến môi trường

Có thể sao chép `.env.example` thành `.env` cục bộ. Biến shell ưu tiên hơn giá trị trong `.env` ở CLI. Giữ key trống khi chạy mock.

| Biến | Mặc định và mục đích |
|---|---|
| `LLM_MODE` | `mock` cho core, chấm và S5 tất định. `live` gọi provider. `replay` đọc cache `.cache/llm/` và báo lỗi nếu thiếu mục. |
| `OPENROUTER_API_KEY`, `LLM_API_KEY` | Trống. Client dùng `LLM_API_KEY` nếu cấu hình gateway hoặc dùng key OpenRouter trong live. |
| `LLM_BASE_URL` | `https://openrouter.ai/api/v1`. Gateway Day 23 tùy chọn dùng `http://127.0.0.1:29230/v1`. Ollama cục bộ dùng `http://127.0.0.1:11434/v1` cùng `LLM_PROVIDER=ollama`, không cần key và tính 0 USD. |
| `LLM_PROVIDER` | Trống. Chỉ đặt `ollama` khi gọi Ollama trên máy; gateway loopback không có biến này vẫn tính giá và trần ngân sách. |
| `LLM_MODEL`, `LLM_MODEL_BACKUP` | `google/gemini-2.5-flash-lite`, `openai/gpt-4.1-nano`. Muốn chạy Qwen3-1.7B như slide s97 thì dùng `qwen3:1.7b` qua Ollama ([STRETCH](STRETCH.md#s5--mock-và-rà-soát)); OpenRouter hiện không có provider nào phục vụ Qwen3-1.7B. |
| `LLM_MAX_USD` | `0.05`, trần chi phí mỗi phiên. S5 có giới hạn 10 lượt. |
| `LAB_PORT_BASE` | `29200` cục bộ. `29400` trong môi trường kiểm chứng Linux dùng chung. |
| `COMPOSE_PROJECT_NAME` | `t2d20` cục bộ. Máy dùng chung cấp tên `vin-t2d20-<mục-đích>`. |
| `POSTGRES_PASSWORD` | CLI tự sinh khi cần cho S4. |
| `LAB_OPA_BIN` | Đường dẫn binary OPA tùy chọn, S3 cũng tìm `opa` trong `PATH`. |

| Cổng cục bộ | Offset | Công dụng |
|---|---:|---|
| 29200 | +0 | Cổng cơ sở, core không lắng nghe |
| 29201 | +1 | API Marquez |
| 29202 | +2 | Admin và healthcheck Marquez |
| 29203 | +3 | Web Marquez |

Marquez chỉ bind `127.0.0.1`. Trên máy dùng chung dải tương ứng là 29400–29403. Xem cách đổi cổng và dọn project trong [STRETCH](STRETCH.md).

## Chi phí S5

Core và mock đã ghi 0 USD. Giá công bố kiểm ngày `checked_at=2026-11-29` là 0,10 USD/1 triệu token vào và 0,40 USD/1 triệu token ra cho cả hai model theo giá chuẩn. Sáu lượt với tổng 24.000 token vào và 9.000 token ra ước tính 0,006 USD. Số đo live ngày 29/11/2026 với `openai/gpt-4.1-nano`: mỗi lượt S5 dùng 1.709 token vào và 192 token ra (một lượt đầu của prompt cũ: 1.649 và 52), chi phí 0,00014–0,00025 USD. Model mặc định `google/gemini-2.5-flash-lite` chưa đo được vì tài khoản dùng để kiểm bật guardrail ZDR và OpenRouter trả 404. Usage ghi vào `results/llm_usage.jsonl`. [Gemini 2.5 Flash Lite](https://openrouter.ai/google/gemini-2.5-flash-lite), [GPT-4.1 Nano](https://openrouter.ai/openai/gpt-4.1-nano)
