<p align="center">
  <img src="docs/assets/hero.svg" alt="Hợp đồng, chất lượng, lineage và quản trị dữ liệu · Track 2 · Ngày 20" width="100%">
</p>

<p align="center">
  <img alt="Python" src="https://img.shields.io/badge/python-3.11%E2%80%933.13-2e548a?style=flat-square">
  <img alt="Buổi" src="https://img.shields.io/badge/bu%E1%BB%95i-120%E2%80%B2%20%2B%2090%E2%80%B2-1a3355?style=flat-square">
  <img alt="Dữ liệu" src="https://img.shields.io/badge/data-orders%20gi%E1%BA%A3%20l%E1%BA%ADp-2f8f5b?style=flat-square">
  <img alt="Track" src="https://img.shields.io/badge/AI20K-Track%202%20%C2%B7%20Day%2020-667085?style=flat-square">
</p>

<h3 align="center">Bảng orders này đã đủ tin để công bố chưa,<br><em>và nếu chưa thì ai biết, ai bị ảnh hưởng, ai được đọc?</em></h3>

---

> **Ví dụ hư cấu.** Nhà phân phối thiết bị văn phòng, khách hàng, đơn hàng, số điện thoại và số định danh trong [`data/`](data/) đều là dữ liệu tổng hợp. Luật 91/2025/QH15 và Nghị định 356/2025/NĐ-CP là văn bản có thật, được diễn giải ngắn trong [LEGAL_NOTES](docs/LEGAL_NOTES.md).

Nhóm nền tảng cần công bố bảng `orders` cho dashboard, tập huấn luyện và agent hỗ trợ khách hàng. Đơn O-1042 được nhận lại ở cùng offset và bị cộng thành 480.000 VND. Cùng lúc, producer đề nghị đổi cột `status` mà các consumer đang đọc. Day 18 đã đưa dữ liệu CDC vào, Day 19 đã dựng Bronze, Silver và Gold. Day 20 trả lời phần còn lại: **khi nào được công bố, ai bị ảnh hưởng khi hợp đồng đổi, và ai được đọc dữ liệu cá nhân**. Bạn viết sáu phép đo chất lượng, ba cổng giữ con trỏ Gold, cổng hợp đồng trong CI, lineage cấp cột theo OpenLineage, và lớp đọc có kiểm quyền và audit cho agent.

**Hình thức:** bài cá nhân, khoảng 210 phút theo kế hoạch: 120 phút trên lớp (CP1–CP3) và 90 phút sau lớp (CP4–CP6). Cài đặt và CP0 làm trước buổi. Thời gian pilot từ starter là `CHƯA ĐO`.

**Dành cho ai:** đã quen Python và SQL ở mức viết hàm, JOIN và GROUP BY. Core chạy cục bộ với DuckDB nhúng, chế độ mock và dữ liệu tổng hợp; **không cần Docker, không cần key**. Docker chỉ cần cho S4 (Marquez) và S13 (Prometheus), hoặc khi muốn chạy cả lab trong container thay vì cài uv. Mở [`docs/lab/huong-dan-hoc-vien-ngay-20.html`](docs/lab/huong-dan-hoc-vien-ngay-20.html) bằng trình duyệt để xem việc từng mốc, và [`docs/lab/timer-lab-20.html`](docs/lab/timer-lab-20.html) để bấm giờ trên lớp. [Xem các mốc và lệnh tự kiểm](CHECKPOINTS.md).

**Sau buổi học bạn làm được:**
- đo **sáu chiều chất lượng** theo đúng đơn vị đo (grain), mẫu số và nguồn đối chứng, và biết khi nào kết quả là `NO_DATA` chứ không phải `PASS`;
- **giữ con trỏ Gold** ở bản trước khi ứng viên lệch đối soát ở bất kỳ nhóm nào, và cách ly hàng lỗi theo `(rule_id, run_id)`;
- phân loại thay đổi hợp đồng **ODCS 3.2.0** thành minor hoặc major, và chặn major trong **CI** khi chưa có phê duyệt gắn với tệp candidate;
- phát **OpenLineage** RunEvent 2-0-2 có column lineage 1-2-0, truy tác động cấp cột và báo cáo **độ phủ** lineage;
- phân loại **dữ liệu cá nhân** theo Nghị định 356/2025/NĐ-CP, lọc theo vùng, che trường và cho agent đọc qua **PDP có audit**, từ chối mặc định.

## Trước buổi học

1. Cài `uv` và Python theo [hướng dẫn cài đặt](docs/SETUP.md), clone repo, rồi chạy trong thư mục repo:

```bash
uv sync --locked
python3 check_setup.py
```

Không muốn cài uv và Python lên máy thì chạy trong Docker: `docker compose build lab`, rồi `docker compose run --rm lab python check_setup.py`. Image có sẵn extra GX, OPA và datacontract-cli cho stretch; xem [SETUP](docs/SETUP.md#cách-khác-chạy-trong-docker).

Khi thấy `Sẵn sàng`, máy đã chạy được preflight, thu thập được bộ test công khai và chạy được baseline của lab. Bản khởi đầu còn TODO nên nhiều test báo lỗi; `check_setup.py` chỉ kiểm môi trường, không kiểm bài.

2. Chạy CP0 và đọc kết quả: `python run.py baseline` ghi `results/baseline.json`, trong đó O-1042 bị cộng thành 480.000 VND.

Trên Windows, chạy trong PowerShell và bật UTF-8 để script in được tiếng Việt; nếu máy dùng lệnh `python`, thay `py` bằng `python`.

```powershell
$env:PYTHONUTF8 = "1"
py check_setup.py
```

## Lịch buổi học (120 phút trên lớp + 90 phút sau lớp)

```mermaid
flowchart LR
    P["Trước buổi<br/>cài đặt · CP0"] --> C1["0:00 CP1<br/>sáu phép đo"]
    C1 --> C2["0:25 CP2<br/>ba cổng · Gold"]
    C2 --> C3["1:05 CP3<br/>hợp đồng · CI"]
    C3 --> H["1:40 Hỗ trợ<br/>chốt và commit"]
    H --> A["Sau lớp<br/>CP4 · CP5 · CP6"]
```

| Giờ | Phần | Bạn làm ra |
|---|---|---|
| Trước buổi | Cài đặt, preflight, CP0: quan sát O-1042 bị cộng lặp | `results/{preflight,baseline}.json` |
| 0:00–0:25 | **CP1** · Sáu phép đo trên scope và action của lô | `starter/sql/quality.sql`, `starter/quality.py` |
| 0:25–1:05 | **CP2** · Bronze, Silver replay và xung đột, đối soát Gold, giữ con trỏ | `starter/gates.py` |
| 1:05–1:40 | **CP3** · Ba ca tương thích hợp đồng, JUnit và workflow CI | `starter/contract_ci.py`, `.github/workflows/contracts.yml` |
| 1:40–2:00 | Hỗ trợ và chốt: gỡ mốc đang kẹt, commit theo mốc | Commit CP1–CP3 |
| Sau lớp, 30′ | **CP4** · Lineage cấp cột, độ phủ, hai mức tác động | `starter/lineage.py` |
| Sau lớp, 40′ | **CP5** · Nhãn PII, view theo vùng, PDP, audit | `starter/governance.py`, `starter/sql/orders_agent.sql`, `contracts/customers.odcs.yaml` |
| Sau lớp, 20′ | **CP6** · Chạy lại toàn bộ, viết báo cáo, tự kiểm bài nộp | `results/`, `submission/REPORT.md`, `submission/REFLECTION.md` |

## Lab · Công bố bảng orders có kiểm soát (210 phút)

| Mốc | Việc | Lệnh |
|---|---|---|
| CP0 · trước buổi | Cài gói, preflight, quan sát phép cộng lặp O-1042 | `python run.py preflight` · `python run.py baseline` |
| CP1 · 25′ | Viết Q01–Q06 trên scope, tổng hợp severity và action | `python run.py check CP1` |
| CP2 · 40′ | Kiểm envelope, replay, xung đột và đối soát; ca hold phải giữ `gold-prev` | `python run.py check CP2` · `python run.py run --case hold --out .work/cp2-hold` (trả 2) |
| CP3 · 35′ | Phân loại thay đổi ODCS, phê duyệt gắn tệp, JUnit và mã thoát | `python run.py check CP3` · `python run.py ci-matrix --out .work/ci` (BLOCK, BLOCK, PASS) |
| CP4 · 30′ | Lắp RunEvent, column lineage, độ phủ deck 2/3 và full 3/3 | `python run.py check CP4` |
| CP5 · 40′ | Nhãn, che, lọc vùng, PDP: 2 allow, 6 deny, 0 SQL khi deny | `python run.py check CP5` |
| CP6 · 20′ | Chạy lại từ đầu, chấm công khai, viết báo cáo, tự kiểm | `python run.py all` · `python evaluate.py` · `python run.py submit-check` |

Khi bị chậm, ưu tiên CP1 → CP2 → CP3 → CP5 → CP4. Mỗi mốc có fixture riêng nên dừng một mốc vẫn làm được mốc sau. Gợi ý từng hàm ở [PSEUDOCODE](docs/PSEUDOCODE.md); vì sao lab khác slide ở [GUIDE](docs/GUIDE.md).

**Phần mở rộng S1–S14** (cộng tối đa 10) nối lab với công cụ thật: Great Expectations, `datacontract-cli`, OPA, Marquez, Airflow 3, MLflow 3, Prometheus, retention theo Nghị định 356/2025/NĐ-CP. Xem [STRETCH](docs/STRETCH.md) và [ECOSYSTEM](docs/ECOSYSTEM.md).

## Luật chơi

Xem thêm [quy định khi làm bài](RULES.md) và [danh mục tệp được sửa](docs/CONTRACTS.md#tệp-học-viên-sửa).

> [!IMPORTANT]
> - **Không chắc thì giữ.** Cổng nào lệch thì Gold giữ bản trước. `NO_DATA` không phải `PASS`.
> - **Major phải có phê duyệt gắn với đúng tệp candidate.** Phê duyệt cho tệp khác không tính.
> - **Từ chối mặc định.** Request đọc thiếu mã lý do, sai vùng hay sai vai trò thì deny, và deny thì không chạy SQL.
> - **Không để PII thô lọt** vào phản hồi agent, RunEvent hay audit. Agent không đọc bảng gốc.
> - Giữ nguyên `FROZEN.sha256`, `tests/`, `data/`, `lib/`. Mọi tệp trong `results/` phải do chương trình sinh từ commit nộp.
> - Không đưa `.env`, key hay token vào commit. Core chạy mock, không cần key.

## Chấm điểm

Điểm D lấy từ phép kiểm chạy lại trên commit nộp, điểm J từ báo cáo. Bảng dưới lấy từ [rubric chính thức](RUBRIC.md).

<!-- rubric:start -->
| ID | Hạng mục | Điểm | Loại | Bằng chứng |
|---|---|---:|---|---|
| R1 | Q01–Q06 đúng đơn vị, ID và mẫu số (2 × 6). `NO_DATA`, severity và action (2). | 14 | D | `results/quality.json`, CP1 |
| R2 | Bronze (4), Silver replay (3) và xung đột (4), đối soát Gold (4), giữ con trỏ (2), công bố (1), tích hợp (2). | 20 | D | `results/gate.json`, `results/integration.json`, `results/quarantine.jsonl`, CP2 |
| R3 | Phân loại (7), minor, phê duyệt và fixture (2 × 3), JUnit và mã thoát (3), workflow dùng registry base (2). | 18 | D | `results/ci/{summary.json,results.xml}`, `.github/workflows/contracts.yml`, CP3 |
| R4 | Schema và lifecycle (3), `_ol_run_id` (1), facet version (1), `FAIL` khi hold (1), đường cột (3), độ phủ (2), hai mức tác động (2). | 13 | D | `results/lineage/{deck,full,hold}/`, CP4 |
| R5 | PII giá trị (2), span theo bậc (3), nhãn (1), PDP (4), lọc vùng (2), che dữ liệu (2), 0 SQL khi deny (1), audit (2). Trần R5 là 5 khi lộ PII thô hoặc đọc được bảng gốc. | 17 | D | `contracts/customers.odcs.yaml`, `results/{pii.json,access.json,audit.jsonl}`, CP5 |
| R6 | Tái tạo kết quả từ clone sạch, manifest frozen khớp, bản nộp sạch tệp cục bộ. | 3 | D | Lượt chạy lại `python run.py all` và `FROZEN.sha256` |
| R7 | Báo cáo 5 câu × 3 điểm. | 15 | J | `submission/REPORT.md` |
| Bonus | S1–S14 theo phần mở rộng. | +10 tối đa | D | [Bằng chứng stretch](docs/STRETCH.md) |
<!-- rubric:end -->

`final = min(100, core + bonus)` với `core = D + J`, sàn 0. Vi phạm điều kiện áp trần trong [RULES](RULES.md) làm tổng tối đa 40.

Chi tiết: **[`RUBRIC.md`](RUBRIC.md)**.

## Nộp bài

Bài cá nhân. Tạo repo **private** tên `K5-L3L4-Track2-DAY20-HoVaTen-MSSV-Quality-Governance`, đẩy lên nhánh `main`, mời giảng viên, rồi nộp link repo và SHA 40 ký tự của commit cuối trên LMS. Trước khi đẩy:

```bash
python run.py all && python evaluate.py
python run.py submit-check
python3 -m labkit
```

Hạn nộp và quy tắc nộp trễ ở [SUBMISSION](SUBMISSION.md).

## Bản đồ repo

```text
README.md            trang này                       RUBRIC.md          cách chấm điểm
AGENTS.md            dành cho agent đang giúp bạn    SUBMISSION.md      cách nộp và tự kiểm
RULES.md             quy định khi làm bài            CHECKPOINTS.md     đầu ra và lệnh từng mốc
check_setup.py       kiểm tra môi trường             run.py, evaluate.py  chạy lab, chấm công khai
starter/             TODO core: quality, gates, contract_ci, lineage, governance, sql/
contracts/           hợp đồng ODCS orders và customers, luật chất lượng
.github/workflows/   contracts.yml: bước CI của CP3
policy/              Rego cho S3 (OPA)
stretch/             TODO S1–S14; ol_facets.py là helper có sẵn
lib/, lab_api.py     harness và giao diện cấp sẵn (frozen)
schemas/, data/      schema OpenLineage, dữ liệu tổng hợp (frozen)
tests/               phép kiểm công khai, fixture, tests/stretch/
infra/               DAG Airflow mẫu (S11), cấu hình Prometheus (S13)
Dockerfile           image lab: uv, gói theo uv.lock, OPA, datacontract-cli (compose service lab)
docs/                SETUP, GUIDE, PSEUDOCODE, CONTRACTS, LINEAGE, POLICY, STRETCH, ECOSYSTEM, LEGAL_NOTES
docs/lab/            hướng dẫn học viên và đồng hồ lab (mở bằng trình duyệt)
docs/templates/      mẫu REPORT và REFLECTION cho run.py init-report
labkit/              python3 -m labkit: kiểm hình thức trước khi nộp
results/             bằng chứng do chương trình sinh
submission/          REPORT.md và REFLECTION.md
```

<details>
<summary><b>Lỗi thường gặp</b></summary>

| Triệu chứng | Nguyên nhân | Cách gỡ |
|---|---|---|
| `python3: command not found` | Windows dùng `python` hoặc `py` | chạy `py check_setup.py` |
| Chữ Việt in ra lỗi trên Windows | console không dùng UTF-8 | `$env:PYTHONUTF8 = "1"` |
| `Yêu cầu Python 3.11, 3.12 hoặc 3.13` | venv dùng Python khác | `uv python install 3.12`, rồi `uv sync --locked` |
| `Sai phiên bản …` hoặc `Thiếu gói …` | cài ngoài lock | `uv sync --locked`, hoặc đường pip ở [SETUP](docs/SETUP.md) |
| `NotImplementedError: TODO CPn` | hàm chưa viết | mở hàm được nêu, đọc [PSEUDOCODE](docs/PSEUDOCODE.md). Với SQL, bỏ marker TODO sau khi thay truy vấn mẫu |
| `run --case hold` trả 2 | đúng thiết kế: mã 2 là `HOLD` | mở `gate.json`, xác nhận giữ `gold-prev` |
| JUnit có hai failure | hai ca BLOCK có chủ đích | `ci-matrix` vẫn phải trả 0 |
| `Sai SHA-256 hoặc thiếu tệp …` | đã sửa tệp frozen | khôi phục tệp đó từ bản phát hành, giữ mã ở allowlist |
| Cổng 29201–29203 bận | project khác đang chạy | `python run.py down`, hoặc đặt `LAB_PORT_BASE` khác |
| S1 hoặc S3 bị skip | thiếu extra GX hoặc binary OPA | xem [STRETCH](docs/STRETCH.md) |

Bảng đầy đủ: [TROUBLESHOOTING](docs/TROUBLESHOOTING.md).

</details>

## Liên kết với các ngày khác

| Hướng | Ngày | Liên kết với Day 20 |
|---|---|---|
| Nhận | Day 18 | Envelope CDC kiểu Debezium, nhận ít nhất một lần (at-least-once) và replay Kafka p0/40 ở O-1042. `source.source_seq` ánh xạ từ `source.lsn`. `ingest_id` và `ingest_ts` giữ nghĩa lần nhận. |
| Nhận | Day 19 | `lib/silver_rules.py` cấp luật `source_seq` lớn nhất thắng. Manifest ghim `delta_version` hoặc `snapshot_id` trở thành facet `version` trên input của `normalize_orders`. |
| Bàn giao | Day 28 | Ba cổng, cách ly theo `(rule_id, run_id)` và quy tắc chỉ chuyển Gold khi `PUBLISH` làm nền cho `publish_candidate`. `lib/runevent.py` và hai schema RunEvent, column lineage là nguồn cho hợp đồng OpenLineage dùng lại ở Day 28. |
| Liên quan | Day 21 | Q06 và cutoff Gold minh họa độ tươi (freshness) khi phục vụ feature hoặc vector store. |

## Ghi công

Hợp đồng dữ liệu theo [Open Data Contract Standard 3.2.0](https://bitol-io.github.io/open-data-contract-standard/) và [`datacontract-cli`](https://github.com/datacontract/datacontract-cli). Sự kiện lineage theo đặc tả [OpenLineage](https://openlineage.io/) (RunEvent 2-0-2, ColumnLineage 1-2-0, ParentRunFacet 1-2-0, JobTypeJobFacet 2-0-4); đồ thị lineage dùng [Marquez](https://marquezproject.ai/). Phần mở rộng tham chiếu [Great Expectations](https://greatexpectations.io/), [Open Policy Agent](https://www.openpolicyagent.org/), [Apache Airflow](https://airflow.apache.org/) cùng provider OpenLineage, [MLflow](https://mlflow.org/) và [Prometheus](https://prometheus.io/); phiên bản đã kiểm ghi ở [ECOSYSTEM](docs/ECOSYSTEM.md). Phân loại dữ liệu cá nhân, thời hạn xử lý yêu cầu của chủ thể dữ liệu và thời hạn lưu hồ sơ theo Luật Bảo vệ dữ liệu cá nhân 91/2025/QH15 và Nghị định 356/2025/NĐ-CP. Diễn giải ngắn, không chép nguyên văn; đây không phải tư vấn pháp lý. VinUniversity · AI20K · Track 2.

## Góp ý bài lab (30 giây)

Chia sẻ phần hướng dẫn còn khó hiểu qua [form góp ý K5](https://docs.google.com/forms/d/e/1FAIpQLSd8Mh7YkGEn-hnaePgbli4KqJ8-rkzCrFOIjr3YyCcrDs1UHA/viewform?usp=publish-editor), chọn **Track 2**, rồi **L3L4 · Day20**. Form không yêu cầu email, họ tên hoặc MSSV.
