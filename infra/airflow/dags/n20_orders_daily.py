"""DAG minh họa cho S11: chạy cổng chất lượng của lab dưới Airflow 3 và để provider OpenLineage phát lineage.

Không thuộc phần chấm điểm. Mỗi task khai báo inlets/outlets bằng Asset, nên provider
apache-airflow-providers-openlineage phát sự kiện DAG và task có ParentRunFacet trỏ về DAG run,
đúng hình dạng mà stretch/orchestrated_lineage.py mô phỏng. Cách chạy xem docs/STRETCH.md mục S11.

Biến môi trường:
- N20_LAB_ROOT: thư mục gốc của repo lab (mặc định là ba cấp trên file này).
- N20_PYTHON: Python của venv lab (mặc định "<N20_LAB_ROOT>/.venv/bin/python").
"""

import json
import os
from pathlib import Path

from airflow.providers.standard.operators.bash import BashOperator
from airflow.sdk import Asset, dag, task

LAB_ROOT = Path(os.environ.get("N20_LAB_ROOT", Path(__file__).resolve().parents[3]))
PYTHON = os.environ.get("N20_PYTHON", str(LAB_ROOT / ".venv/bin/python"))
NAMESPACE = "file://t2d20"


def asset(name: str) -> Asset:
    """Asset mang tên dataset giống fixture S11 để lineage Airflow khớp lineage lab."""
    return Asset(name=name, uri=f"{NAMESPACE}/{name.replace('.', '/')}")


@dag(dag_id="n20_orders_daily", schedule=None, catchup=False, tags=["n20", "lineage"],
     doc_md=__doc__)
def n20_orders_daily():
    # Chạy pipeline thật của lab; kết quả cổng ghi vào thư mục riêng của từng run.
    quality_gate = BashOperator(
        task_id="quality_gate",
        bash_command=f'"{PYTHON}" run.py run --case fixture --out "results/airflow/{{{{ run_id | replace(":", "_") }}}}"',
        cwd=str(LAB_ROOT),
        inlets=[asset("source.orders")],
        outlets=[asset("silver.orders")],
    )

    @task.short_circuit(inlets=[asset("silver.orders")])
    def gate_allows_publish(run_id=None) -> bool:
        """Đọc gate.json; chỉ cho task sau chạy khi cổng ra PUBLISH."""
        gate = LAB_ROOT / "results/airflow" / run_id.replace(":", "_") / "gate.json"
        return json.loads(gate.read_text()).get("decision") == "PUBLISH"

    @task(inlets=[asset("silver.orders")], outlets=[asset("gold.daily_revenue")])
    def publish_gold(run_id=None) -> str:
        """Ghi nhận việc công bố Gold; lab không có kho thật nên chỉ trả đường dẫn kết quả cổng."""
        return str(LAB_ROOT / "results/airflow" / run_id.replace(":", "_") / "gate.json")

    quality_gate >> gate_allows_publish() >> publish_gold()


n20_orders_daily()
