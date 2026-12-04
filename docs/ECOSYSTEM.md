# Nối lab với hệ sinh thái Track 5 / Module 6

Tài liệu tham khảo, không thuộc phần chấm core. Bảng dưới cho biết mỗi phần của lab ứng với công cụ nào ngoài thực tế, phiên bản đã kiểm ngày 03/12/2026, và mức bằng chứng lab có.

Mức bằng chứng: **chạy thật** là đã chạy công cụ thật và kiểm đầu ra bằng phép kiểm của lab. **Mô phỏng** là lab cài lại hình dạng dữ liệu mà không chạy công cụ. **Chỉ tài liệu** là chưa chạy.

## Bản đồ công nghệ

| Phần của lab | Công cụ thực tế | Phiên bản | Bằng chứng | Ghi chú |
|---|---|---|---|---|
| CP4, S4 · lineage cấp cột | OpenLineage RunEvent 2-0-2, ColumnLineage 1-2-0; Marquez | Marquez 0.51.1 | Chạy thật (S4) | Replay trả 8 mã 201. |
| S11 · lineage tới orchestrator | Apache Airflow 3 + `apache-airflow-providers-openlineage` | Airflow 3.4.0, provider 2.21.0 (theo constraints-3.4.0) | Chạy thật | Xem mục dưới. |
| S12 · lineage dữ liệu → model | MLflow 3 (`log_inputs`, dataset digest) | `mlflow-skinny` 3.18.0, backend sqlite | Chạy thật (phép kiểm round-trip, extra `obs`) | Backend file store không dùng được cho dataset input; cần sqlite và `sqlalchemy`/`alembic`. |
| S13 · metric chất lượng | Prometheus + Pushgateway (Grafana đọc từ Prometheus) | Prometheus v3.16.0, Pushgateway v1.11.4, `prometheus-client` 0.26.0 | Chạy thật (profile `obs`) | Text exposition 0.0.4. Scrape Pushgateway phải bật `honor_labels`. |
| CP3, S2 · hợp đồng dữ liệu | ODCS 3.2.0, `datacontract-cli` | 1.2.12 | Chạy thật (`lint`, `breaking`) | Cần Python ≥ 3.10. |
| S3 · chính sách | Open Policy Agent, Rego v1 | 1.23.0 | Chạy thật (checksum đã kiểm) | |
| S1 · bộ kiểm chất lượng | Great Expectations | theo `requirements-gx.lock` | Chạy thật | Soda Core 4 là lựa chọn thay thế dạng hợp đồng YAML (`soda contract verify`); lab không cài. |
| S14 · retention | `slaProperties` retention của ODCS; Luật 91/2025/QH15, Nghị định 356/2025/NĐ-CP | | Mô phỏng logic | Căn cứ ở [LEGAL_NOTES](LEGAL_NOTES.md). |
| Catalog | DataHub, OpenMetadata, Unity Catalog OSS | xem bảng catalog | Chỉ tài liệu | Lab không dựng catalog. |
| CP1 Q04 · miền giá trị | dbt `accepted_values` (slide s28) | dbt ≥ 1.10.5 | Chỉ tài liệu | Từ dbt 1.10.5, tham số của test đặt dưới khóa `arguments`. Miền phải có `refunded` như hợp đồng của lab. |
| S6 · quan sát dữ liệu | Elementary `volume_anomalies`, `freshness_anomalies` (slide s56) | | Mô phỏng logic | `baseline_band` của S6 làm cùng phép tính với `anomaly_sensitivity: 3` và `anomaly_direction: drop` trên lịch sử cùng khung giờ. Elementary học dải từ cửa sổ huấn luyện (mặc định 14 ngày). |
| CP5 · PII tiếng Việt | Microsoft Presidio (slide s94) | | Chỉ tài liệu | Xem [ghi chú ngoài lab](#ghi-chú-ngoài-lab). |
| S5 · model cục bộ | Ollama + Qwen3-1.7B (slide s97) | `qwen3:1.7b` | Tùy chọn | Xem [STRETCH](STRETCH.md#s5--mock-và-rà-soát). |

## S11 · Sự kiện Airflow thật trông thế nào

DAG mẫu `infra/airflow/dags/n20_orders_daily.py` chạy cổng chất lượng của lab trong một task, rồi dùng `short_circuit` để chỉ công bố Gold khi `gate.json` có `decision == "PUBLISH"`. Chạy bằng `airflow dags test` với transport file, provider phát 7 sự kiện. Cả 7 sự kiện đều qua `stretch.ol_facets.validate_full`. Quan sát được:

- Job của task tên là `n20_orders_daily.<task_id>`, mang `jobType` `TASK`, integration `AIRFLOW`, processingType `BATCH`.
- Facet `parent` và `root` của task trỏ về lần chạy DAG. `runId` của DAG khớp với run cha của task.
- DAG có sự kiện `COMPLETE` với `jobType` `DAG`. Dưới `airflow dags test` không có `START` cho DAG, nên phép kiểm không được giả định luôn có cặp START/COMPLETE cho DAG.
- Tên dataset lấy theo phần path của URI Asset, ví dụ `/source/orders` trong namespace `file://t2d20`. Muốn tên trùng với fixture S11 (`source.orders`) thì phải chuẩn hóa khi nối hai nguồn lineage.
- `producer` là `https://github.com/apache/airflow/tree/providers-openlineage/2.21.0`.

Bản mô phỏng trong S11 đặt tên giống provider để học viên so được với sự kiện thật. Cách chạy DAG ở [STRETCH](STRETCH.md#s11s14--chạy-với-công-cụ-thật).

## Catalog nhận lineage OpenLineage

| Catalog | Phiên bản tham chiếu | Cách nhận OpenLineage | Lưu ý |
|---|---|---|---|
| Marquez | 0.51.1 | `POST /api/v1/lineage` | Đã dùng trong S4. Bản tham chiếu của đặc tả OpenLineage. |
| DataHub | 1.9.1 | `POST /openapi/openlineage/api/v1/lineage`. Với HTTP transport: `url` = `…/openapi/openlineage/`, `endpoint` = `api/v1/lineage` | Cần token. Bản gần đây đòi quyền Edit Entity và Edit Lineage (trả 403 nếu thiếu). Tài liệu DataHub nói lineage cấp cột qua endpoint này chưa đầy đủ, và khuyên dùng plugin Airflow/Spark riêng của DataHub để tích hợp chặt hơn. |
| OpenMetadata | 2.1.1 | HTTP API trong server (pipeline service mặc định `openlineage`), hoặc connector OpenLineage đọc từ Kafka/Kinesis | Bảng và asset phải được ingest trước khi gửi sự kiện. Gửi sự kiện cần quyền EditLineage. |
| Unity Catalog OSS | 0.7.0 | Không có | Lineage tự động chỉ có ở Unity Catalog bản quản lý trên Databricks. Bản 0.7.0 tập trung vào Iceberg REST catalog. |

Gợi ý cho bài nói: lab dùng Marquez vì nhẹ và là bản tham chiếu. Sự kiện `events.jsonl` của lab là RunEvent chuẩn, nên về nguyên tắc gửi được sang DataHub hoặc OpenMetadata bằng HTTP transport. Lab chưa kiểm điều này; muốn khẳng định thì phải chạy thật.

## Ghi chú ngoài lab

Presidio nhận được số điện thoại Việt Nam khi cấu hình `PhoneRecognizer(supported_regions=["VN"])` trong mã Python; tệp cấu hình YAML không đặt được tham số này. Presidio Analyzer còn cần một model NLP của spaCy hoặc tương đương, nặng hơn nhiều so với phần còn lại của lab. Vì vậy CP5 dùng regex và span có kiểm precision/recall; lab không cài Presidio. Ai muốn thử có thể so detector của CP5 với Presidio trên cùng ghi chú tự do.

## Nguồn

- [Tài liệu OpenLineage của DataHub](https://docs.datahub.com/docs/lineage/openlineage), [PR #19733 về phân quyền endpoint](https://github.com/datahub-project/datahub/pull/19733)
- [Connector OpenLineage của OpenMetadata](https://docs.open-metadata.org/v2.0.x/connectors/pipeline/openlineage), [Hướng dẫn tương thích OpenLineage](https://docs.open-metadata.org/v2.0.x/how-to-guides/data-lineage/openlineage)
- [Bản phát hành Unity Catalog](https://github.com/unitycatalog/unitycatalog/releases), [Issue #1961 về 0.7.0 RC1](https://github.com/unitycatalog/unitycatalog/issues/1961)
- [Tham chiếu ngôn ngữ hợp đồng Soda v4](https://docs.soda.io/soda-v4/reference/contract-language-reference)
- [Provider OpenLineage của Airflow](https://airflow.apache.org/docs/apache-airflow-providers-openlineage/stable/index.html), [constraints-3.4.0](https://raw.githubusercontent.com/apache/airflow/constraints-3.4.0/constraints-3.12.txt)
- [Elementary `volume_anomalies`](https://docs.elementary-data.com/data-tests/anomaly-detection-tests/volume-anomalies), [cửa sổ huấn luyện](https://docs.elementary-data.com/data-tests/anomaly-detection-configuration/training-period)
- [Presidio CHANGELOG](https://raw.githubusercontent.com/microsoft/presidio/main/CHANGELOG.md), [issue #2502 về vùng của PhoneRecognizer](https://github.com/data-privacy-stack/presidio/issues/2502)
- [Qwen3-1.7B](https://huggingface.co/Qwen/Qwen3-1.7B), [Ollama `qwen3:1.7b`](https://ollama.com/library/qwen3:1.7b-q4_K_M), [Ollama issue #17969 về thinking qua `/v1`](https://github.com/ollama/ollama/issues/17969), [OpenRouter Qwen3-1.7B](https://openrouter.ai/qwen/qwen3-1.7b)
- [MLflow dataset tracking](https://mlflow.org/docs/latest/ml/dataset/), [Prometheus exposition format](https://prometheus.io/docs/instrumenting/exposition_formats/), [Pushgateway](https://github.com/prometheus/pushgateway)
