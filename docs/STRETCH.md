# Phần mở rộng S1–S14

Chọn sau các checkpoint core. Điểm cộng tối đa 10. Các đầu vào dưới đây dùng fixture tổng hợp.

Mọi phần mở rộng đều là TODO chưa cài: `stretch/gx_suite.py` (S1), `stretch/dcc_parity.py` (S2), `policy/orders_authz.rego` (S3), `stretch/replay_lineage.py` (S4), `stretch/draft_contract.py` và `stretch/draft_review.py` (S5), `stretch/volume.py` (S6), `stretch/training_gate.py` (S7), `stretch/erasure.py` (S8), `stretch/unit_drift.py` (S9), `stretch/escalation.py` (S10), `stretch/orchestrated_lineage.py` (S11), `stretch/training_lineage.py` (S12), `stretch/quality_metrics.py` (S13), `stretch/retention.py` (S14). `stretch/ol_facets.py` là helper có sẵn, không phải TODO.

`evaluate.py` không tính điểm cộng. Giảng viên xác nhận bonus bằng cách chạy lại phép kiểm trong `tests/stretch/` và đối chiếu tệp bằng chứng; phép kiểm báo `skipped` không được tính. Định dạng giá trị trả về nằm trong docstring của từng hàm.

| Mã | Phép kiểm công khai |
|---|---|
| S1 | `python -m pytest tests/stretch/test_s1_gx.py -q` (cần extra `gx`) |
| S2 | `python -m pytest tests/stretch/test_s2_dcc.py -q` (cần mạng ở lần tải đầu) |
| S3 | `python -m pytest tests/stretch/test_s3_opa_parity.py -q` (cần OPA) |
| S4 | `python -m pytest -m docker tests/stretch/test_s4_marquez.py -q` (cần Marquez đang chạy) |
| S5 | `python -m pytest tests/stretch/test_s5_draft.py -q` |
| S6–S8 | `python -m pytest tests/stretch/test_s6_s8.py -q` |
| S9–S10 | `python -m pytest tests/stretch/test_s9_s10.py -q` |
| S11–S14 | `python -m pytest tests/stretch/test_s11_s14.py -q` (phép kiểm MLflow của S12 cần extra `obs`) |

| Mã | Điểm | Việc làm và điều kiện đạt | Kiểm và bằng chứng |
|---|---:|---|---|
| S1 | +2 | Tạo GX Checkpoint từ datasource pandas, asset, batch, suite và ValidationDefinition. So kết luận Q03–Q05 trên cùng dữ liệu. Ch3 s20–s31. | `uv sync --locked --extra gx`, rồi `python -m pytest tests/stretch/test_s1_gx.py -q` |
| S2 | +2 | Chạy `breaking` và `ci --server lab --output-format junit` bằng DCC trên ba ca CP3. Giải thích vì sao kết quả cấu trúc và schema có thể khác cổng phê duyệt. Ch4 s38–s44. | `python stretch/dcc_parity.py`. Nộp `results/stretch/dcc_parity.json` và ba tệp JUnit. |
| S3 | +2 | Hoàn thiện Rego theo s72, từ chối mặc định và đối chiếu 20 input với PDP. | `opa test policy/`, rồi `python -m pytest tests/stretch/test_s3_opa_parity.py -q`. Kỳ vọng 6 policy test và parity 20/20. |
| S4 | +1 | Phát lại ca full vào Marquez, đối chiếu run ID và đồ thị. Ch7 s75–s82. | Theo quy trình bên dưới. Nộp `results/stretch/marquez_jobs.json`. |
| S5 | +2 | Nháp ODCS từ tối đa 50 lần nhận đã lọc trường, rồi so hợp đồng chuẩn và phát hiện đủ 4 sai lệch mock. B-M1 s97. | `python stretch/draft_contract.py`, rồi `python -m pytest tests/stretch/test_s5_draft.py -q`. Nộp bản nháp, `draft_review.json` và `results/llm_usage.jsonl`. |
| S6 | +2 | Quan sát dữ liệu sau công bố theo Ch5 s45–s58, gồm năm tín hiệu. `volume_check`: 1.000 → 260 cho tỷ lệ 0,26, `WARN` ở ngưỡng 0,75 (s49). `freshness_check`: kiểm lúc 08:20, mốc mới nhất 08:01, tuổi 19 phút > 15 phút nên `WARN` (s48). `baseline_band`: lịch sử 940, 984, 1.020 cùng khung giờ, dải trung bình ± 3 độ lệch chuẩn ≈ 861–1.102, hôm nay 260 cho z ≈ −18 nên `WARN` (s54, s56). `distribution_check`: tỷ trọng `paid` 22 %, 23 %, 21 % rồi còn 4 % nên `WARN` (s50). `slo_check`: 199/200 = 0,995 ≥ 0,99 nên `PASS`, còn 0,5 ngân sách lỗi (s54). | `python -m pytest tests/stretch/test_s6_s8.py -q -k s6`. Kỳ vọng 5 test S6 đạt. |
| S7 | +1 | Tìm feature xuất hiện sau mốc dự báo và đơn bị chia giữa nhiều split. Ch8 s85. | Gọi `check_training` trên hàng có `available_at > prediction_at` và một đơn có hai split. Kỳ vọng `HOLD` và hai nhóm ID nguyên nhân. |
| S8 | +2 | Duyệt lineage để tìm tài sản chứa `customer_id`, phân loại `delete`, `retain_legal_hold` hoặc `escalate`, ghi mã lý do và audit. Ch7 s73, s75–s77. | `python stretch/erasure.py`. Nộp `results/stretch/erasure_plan.json`. |
| S9 | +1 | Lệch đơn vị mà giữ kiểu (tình huống km → m của Track 5 Ngày 4). Đọc `unit` trong `customProperties` của ODCS, phân loại đổi đơn vị là major. Trên dữ liệu, so trung vị với nền; tỷ lệ ngoài [0,5; 2] thì `BLOCK`, rỗng thì `NO_DATA`. | Gọi `classify_unit_change` và `unit_drift_check` với `tests/fixtures/s9/contracts.json`. Kỳ vọng `ship_distance` km → m major và tỷ lệ 1000 `BLOCK`. |
| S10 | +1 | Áp governance charter cho sự cố (Track 5 Ngày 2 và Ngày 5): kiểm RACI có đúng một A, chọn người quyết định và người duyệt ngoại lệ theo severity, tính hạn phản hồi, chọn consumer cần thông báo theo cột bị ảnh hưởng và liệt kê bằng chứng phải lưu. | Gọi `validate_raci` và `escalation_decision` với `tests/fixtures/s10/charter.json`. Dùng kết quả làm cơ chế cho câu R3 của REPORT. |
| S11 | +2 | Lineage tới mức orchestrator (Track 5 / Module 6: Airflow). Phát RunEvent theo cách provider OpenLineage của Airflow 3 đặt tên: job DAG là `dag_id`, job task là `dag_id.task_id`, task mang `ParentRunFacet` 1-2-0 trỏ về lần chạy DAG (kèm `root`) và `JobTypeJobFacet` 2-0-4 (`BATCH`/`AIRFLOW`/`DAG` hoặc `TASK`). Task lỗi làm DAG `FAIL` và task sau không chạy. Suy ra đồ thị task từ dataset bàn giao. | Gọi `dag_run_events` và `derive_task_graph` với `tests/fixtures/s11/dag.json`. Kỳ vọng 10 sự kiện hợp lệ theo `validate_full`, 8 sự kiện khi `publish_gold` lỗi, và 3 cạnh. Mẫu DAG thật ở `infra/airflow/dags/n20_orders_daily.py`. |
| S12 | +2 | Nối snapshot Gold đã PUBLISH với run huấn luyện MLflow 3 (Track 5 / Module 6: MLflow). Cổng chưa PUBLISH thì không cho huấn luyện. Ghi tag `lineage.*`, dataset input có digest, và phát RunEvent có facet tùy biến `mlflow` để đi ngược từ model về dữ liệu. | Gọi `training_run_record` và `training_event` với `tests/fixtures/s12/training.json`. Tùy chọn: `uv sync --locked --extra obs` rồi chạy phép kiểm round-trip với MLflow backend sqlite. |
| S13 | +1 | Xuất kết quả chất lượng thành metric Prometheus (Track 5 / Module 6: Prometheus + Grafana). Viết text exposition 0.0.4 bằng tay, thoát nhãn đúng, không phát NaN, chỉ cập nhật mốc thành công khi batch PASS/WARN. Tùy chọn đẩy lên Pushgateway. | Gọi `render_metrics` với `tests/fixtures/s13/quality.json`. Tùy chọn: `docker compose --profile obs up -d` rồi `push_metrics(..., "http://127.0.0.1:29204")`. |
| S14 | +2 | Retention và hạn xử lý yêu cầu của chủ thể dữ liệu (Luật 91/2025/QH15, Nghị định 356/2025/NĐ-CP). Đọc `slaProperties` retention của ODCS 3.2.0, lập kế hoạch keep/purge/legal hold, bắt lỗi chính sách (thiếu retention, hồ sơ vi phạm lưu dưới 5 năm), tính hạn phản hồi 02 ngày làm việc và hạn thực hiện 10/15/20 ngày. | Gọi `contract_retention_days`, `retention_plan` và `dsar_deadlines` với `tests/fixtures/s14/retention.json`. Căn cứ ở [LEGAL_NOTES](LEGAL_NOTES.md). |

## S2 · Cài CLI riêng

```sh
uv tool run --python 3.12 --from 'datacontract-cli[duckdb]==1.2.12' datacontract --version
```

Dùng định dạng file DuckDB tương thích `v1.4.0` cho adapter DCC. Lượt đối chiếu đã ghi `breaking` trả 1 và `ci` trả 0 ở cả ba ca. Ngày 03/12/2026 đã chạy lại với 1.2.12 (cần Python ≥ 3.10): `lint` hợp đồng orders hợp lệ, `breaking` trả 0 khi so với chính nó và 1 khi bỏ một cột. Phê duyệt từ registry vẫn là điều kiện của cổng core.

## S3 · Kiểm binary OPA

Dùng OPA 1.23.0 Linux amd64 tĩnh. Tải `opa_linux_amd64_static` cùng tệp checksum từ bản phát hành, rồi chạy từ thư mục tải.

```sh
sha256sum -c opa_linux_amd64_static.sha256
./opa_linux_amd64_static version
export LAB_OPA_BIN="$PWD/opa_linux_amd64_static"
```

Chuyển về thư mục có `run.py` trong cùng shell, rồi chạy các phép kiểm.

```sh
"$LAB_OPA_BIN" test policy/
python -m pytest tests/stretch/test_s3_opa_parity.py -q
```

Giá trị SHA-256 của `opa_linux_amd64_static` v1.23.0 đã đối chiếu với tệp `.sha256` của bản phát hành ngày 03/12/2026 là `5a3fe2aee94c370a5cdf59acca2101e2a48ae17d2cf911d45f0af6cdd3fe4e6a`. Bản tải cho hệ điều hành khác dùng checksum tương ứng với chính artifact đó (ví dụ `opa_darwin_arm64_static`: `d20ed65d9aefffa419eb59a270f95f00104d98177649c292eb2761eaa1e03651`, đã kiểm `shasum -a 256 -c`). Từ OPA 1.0, cú pháp Rego v1 là mặc định: dùng `if` và `contains`, không cần `import rego.v1`. [Phát hành OPA 1.23.0](https://github.com/open-policy-agent/opa/releases/tag/v1.23.0)

## S4 · Chạy và dọn Marquez

1. Hoàn thành CP4 và tạo ca full bằng `python run.py all`. Trên máy Linux dùng chung, chọn tên project riêng và đặt cổng cơ sở 29400. Các lệnh bên dưới dùng mặc định cục bộ 29200.
2. Kiểm ba cổng loopback và khởi động profile. Lệnh `up` chờ healthcheck, tự sinh mật khẩu cho Postgres và chỉ bind trên `127.0.0.1`.

   ```sh
   python run.py preflight
   python run.py up
   python run.py status
   curl -fsS http://127.0.0.1:29202/healthcheck
   ```

3. Cài `replay` trong `stretch/replay_lineage.py` trước. Script đọc `LAB_PORT_BASE` từ biến shell, không đọc `.env`. Phát lại sự kiện và mở giao diện web ở cổng 29203. Dùng `normalize_orders` để so một run ID giữa API và `events.jsonl`. Đối chiếu hướng cạnh với `graph.mmd`.

   ```sh
   python stretch/replay_lineage.py --events results/lineage/full/events.jsonl --url http://127.0.0.1:29201/api/v1/lineage
   ```

   Marquez 0.51.1 đã trả 8 mã HTTP 201 trong lượt kiểm. Replay chấp nhận 200 hoặc 201. Khi chạy với cổng cơ sở khác, dùng API ở offset +1, admin +2 và web +3.

4. Dù kiểm đạt hay lỗi, chạy `python run.py down` với cùng tên project. Lệnh dọn container và volume của project đó. Nếu thiếu Docker hoặc image không chạy trên kiến trúc hiện tại, dùng `graph.mmd` cho bằng chứng core CP4.

Chạy trong container lab thì xem [SETUP](SETUP.md#cách-khác-chạy-trong-docker): container gọi Marquez qua `LAB_MARQUEZ_URL=http://api:5000` thay cho cổng 29201.

## S5 · Mock và rà soát

Giữ `LLM_MODE=mock` khi chạy phép kiểm. `run` gọi `review`, ghi bản nháp và kết quả. Bốn mã sai lệch là `PHONE_CLASSIFICATION`, `AMOUNT_REQUIRED`, `STATUS_ENUM`, `PRIMARY_KEY`. Tách bản nháp khỏi hợp đồng hiện hành. Đối chiếu phân loại, thuộc tính required, enum và khóa chính. Mock đã ghi một lượt 0 USD. Live là tùy chọn và có giới hạn 10 lượt, trần 0,05 USD mỗi phiên. Đầu ra của mô hình thật không ổn định: prompt cần mô tả cấu trúc ODCS mong đợi, và bản nháp không đọc được thành YAML hoặc sai cấu trúc phải được ghi nhận là một vấn đề (bản tham chiếu dùng mã `INVALID_DRAFT`) thay vì làm chương trình dừng. [Môi trường và giá](ENVIRONMENT.md)

Slide B-M1 s97 dùng Qwen3-1.7B. Muốn chạy model này trên máy, không cần key và không tốn phí, cài [Ollama](https://ollama.com/library/qwen3) rồi chạy:

```sh
ollama pull qwen3:1.7b
LLM_MODE=live LLM_PROVIDER=ollama LLM_BASE_URL=http://127.0.0.1:11434/v1 LLM_MODEL=qwen3:1.7b python stretch/draft_contract.py
```

Khi đặt `LLM_PROVIDER=ollama` và `LLM_BASE_URL` trỏ về `127.0.0.1`, `localhost` hoặc `::1`, lab ghi đơn giá 0 cho model đó trong lượt gọi, không đòi key và không gửi key OpenRouter tới Ollama. Cần khai báo `LLM_PROVIDER` vì gateway Day 23 cũng chạy ở loopback nhưng chuyển tiếp tới provider tính phí, nên lượt gọi qua gateway vẫn giữ đơn giá và trần ngân sách. Với model tên bắt đầu bằng `qwen3`, lab thêm `/no_think` vào tin nhắn cuối để tắt chế độ suy luận, rồi bỏ khối `<think>…</think>` ở đầu câu trả lời. Model 1,7B thường viết YAML sai cấu trúc hơn model lớn, nên đây là dịp tốt để thấy mã `INVALID_DRAFT` hoạt động. Phép kiểm và chấm điểm vẫn dùng mock.

## S11–S14 · Chạy với công cụ thật

Phép kiểm S11–S14 chạy offline trên fixture. Các bước dưới đây là tùy chọn, dùng để so bản mô phỏng với công cụ thật. Bản đồ công cụ và phiên bản ở [ECOSYSTEM](ECOSYSTEM.md).

### S11 · DAG Airflow phát OpenLineage

Cài Airflow vào một venv riêng, không cài vào venv của lab. Dùng file constraints để có provider OpenLineage đúng bản đi kèm (2.21.0 với Airflow 3.4.0).

```sh
uv venv -p 3.12 /tmp/af/.venv
uv pip install -p /tmp/af/.venv/bin/python "apache-airflow==3.4.0" apache-airflow-providers-openlineage \
  --constraint https://raw.githubusercontent.com/apache/airflow/constraints-3.4.0/constraints-3.12.txt
```

Chạy từ thư mục có `run.py`. Venv của lab (`.venv`) chạy pipeline, venv Airflow chỉ điều phối.

```sh
export AIRFLOW_HOME=/tmp/af-home N20_LAB_ROOT="$PWD"
export AIRFLOW__CORE__DAGS_FOLDER="$PWD/infra/airflow/dags" AIRFLOW__CORE__LOAD_EXAMPLES=False
export AIRFLOW__OPENLINEAGE__NAMESPACE=t2d20
export AIRFLOW__OPENLINEAGE__TRANSPORT='{"type": "file", "log_file_path": "/tmp/af-home/ol.jsonl", "append": true}'
/tmp/af/.venv/bin/airflow db migrate
/tmp/af/.venv/bin/airflow dags test n20_orders_daily
```

Kiểm từng sự kiện bằng helper của lab:

```sh
python -c "import json; from stretch.ol_facets import validate_full; [validate_full(json.loads(l)) for l in open('/tmp/af-home/ol.jsonl')]; print('OK')"
```

Kết quả ngày 03/12/2026:

- Khi core đã hoàn thành: 7 sự kiện, gồm START/COMPLETE cho ba task và COMPLETE cho DAG. Cả 7 qua `validate_full`.
- Khi core còn TODO: `quality_gate` lỗi, chỉ có 3 sự kiện (START và FAIL của task, FAIL của DAG), và task sau không chạy. Đây cũng là lineage hợp lệ, cùng hình dạng với ca lỗi trong fixture S11.

Lưu ý: `airflow dags test` không phát START cho DAG, và tên dataset lấy theo path của URI Asset (`/source/orders`), khác tên trong fixture (`source.orders`). Chi tiết ở [ECOSYSTEM](ECOSYSTEM.md#s11--sự-kiện-airflow-thật-trông-thế-nào). Xóa `/tmp/af-home` và `results/airflow/` khi xong.

### S12 · MLflow

```sh
uv sync --locked --extra obs
python -m pytest tests/stretch/test_s11_s14.py -q -k s12
```

Phép kiểm round-trip dùng backend sqlite trong thư mục tạm. Backend file store của MLflow 3 không ghi được dataset input.

### S13 · Prometheus và Pushgateway

```sh
docker compose --profile obs up -d
python -c "import json; from stretch.quality_metrics import render_metrics, push_metrics; d = json.load(open('tests/fixtures/s13/quality.json')); push_metrics(render_metrics(d['rules'], 'WARN', d['finished_at']), 'http://127.0.0.1:29204')"
curl -fsS 'http://127.0.0.1:29205/api/v1/query?query=n20_quality_rule_pass_ratio'
docker compose --profile obs down -v
```

Pushgateway ở cổng 29204, Prometheus ở 29205, chỉ bind `127.0.0.1`. Prometheus scrape Pushgateway mỗi 15 giây với `honor_labels: true` để giữ nhãn `job` của batch ([infra/prometheus.yml](../infra/prometheus.yml)). Đổi cổng bằng `LAB_PUSHGATEWAY_PORT` và `LAB_PROMETHEUS_PORT`. Lượt kiểm ngày 03/12/2026: push trả 200, truy vấn trả Q01 = 1 và Q03 = 0,9825 với `job=n20_quality`.

### S14 · Retention

Không cần công cụ ngoài. Đọc mục Retention trong [LEGAL_NOTES](LEGAL_NOTES.md#retention-s14) trước khi cài.
