from datetime import datetime, timezone

import pytest

from lib.io import read_json
from lib.paths import FIXTURES
from stretch.ol_facets import NAMESPACE, validate_full
from stretch.orchestrated_lineage import dag_run_events, derive_task_graph
from stretch.quality_metrics import render_metrics
from stretch.retention import contract_retention_days, dsar_deadlines, retention_plan
from stretch.training_lineage import TRAIN_JOB, log_to_mlflow, training_event, training_run_record

pytestmark = pytest.mark.stretch


def attempt(label, function, *args, **kwargs):
    try:
        return function(*args, **kwargs)
    except NotImplementedError:
        pytest.skip(f"Stretch {label} chưa làm")


def _dag():
    return read_json(FIXTURES / "s11/dag.json")


def test_s11_dag_run_is_parent_of_every_task():
    dag = _dag()
    events = attempt("S11", dag_run_events, dag["dag_id"], dag["logical_date"], dag["tasks"])
    assert len(events) == 10, "DAG START + 4×(START, COMPLETE) + DAG COMPLETE"
    for event in events:
        validate_full(event)
    first, last = events[0], events[-1]
    assert first["job"]["name"] == last["job"]["name"] == dag["dag_id"]
    assert (first["eventType"], last["eventType"]) == ("START", "COMPLETE")
    assert first["run"]["runId"] == last["run"]["runId"], "Một lần chạy DAG giữ một runId"
    assert first["job"]["facets"]["jobType"]["jobType"] == "DAG"
    tasks = events[1:-1]
    assert {e["job"]["name"] for e in tasks} == {f"{dag['dag_id']}.{t['task_id']}" for t in dag["tasks"]}
    for event in tasks:
        parent = event["run"]["facets"]["parent"]
        assert parent["run"]["runId"] == first["run"]["runId"], "Task trỏ về lần chạy DAG"
        assert parent["job"] == {"namespace": NAMESPACE, "name": dag["dag_id"]}
        assert parent["root"]["run"]["runId"] == first["run"]["runId"]
        assert event["job"]["facets"]["jobType"] == {
            **event["job"]["facets"]["jobType"], "processingType": "BATCH", "integration": "AIRFLOW", "jobType": "TASK"}
    times = [e["eventTime"] for e in events]
    assert times == sorted(times) and times[0] == dag["logical_date"]
    again = dag_run_events(dag["dag_id"], dag["logical_date"], dag["tasks"])
    assert again == events, "Cùng logical_date thì phát lại giống hệt (runId tất định)"


def test_s11_failed_task_stops_downstream():
    dag = _dag()
    events = attempt("S11", dag_run_events, dag["dag_id"], dag["logical_date"], dag["tasks"], "publish_gold")
    assert len(events) == 8
    assert events[-1]["eventType"] == "FAIL" and events[-1]["job"]["name"] == dag["dag_id"]
    assert events[-2]["eventType"] == "FAIL" and events[-2]["job"]["name"].endswith(".publish_gold")
    assert not any(e["job"]["name"].endswith(".serve_orders_agent") for e in events), "Task sau lỗi không chạy"


def test_s11_task_graph_from_dataset_handoff():
    dag = _dag()
    events = attempt("S11", dag_run_events, dag["dag_id"], dag["logical_date"], dag["tasks"])
    prefix = dag["dag_id"] + "."
    assert attempt("S11", derive_task_graph, events) == [
        {"upstream": prefix + "ingest_orders", "downstream": prefix + "normalize_orders", "dataset": "bronze.order_events"},
        {"upstream": prefix + "normalize_orders", "downstream": prefix + "publish_gold", "dataset": "silver.orders"},
        {"upstream": prefix + "normalize_orders", "downstream": prefix + "serve_orders_agent", "dataset": "silver.orders"},
    ]
    failed = dag_run_events(dag["dag_id"], dag["logical_date"], dag["tasks"], "publish_gold")
    assert [e["downstream"] for e in derive_task_graph(failed)] == [prefix + "normalize_orders"], (
        "Chỉ task COMPLETE mới tạo cạnh"
    )


def test_s12_gate_blocks_training():
    data = read_json(FIXTURES / "s12/training.json")
    record = attempt("S12", training_run_record, data["gate_hold"], data["snapshot"], data["params"])
    assert record == {"allowed": False, "reason": "GATE_HOLD", "tags": {}}
    with pytest.raises(ValueError):
        attempt("S12", training_event, record, "abc", "n20_cancel", "2026-12-04T02:00:00Z")


def test_s12_run_points_back_to_snapshot():
    data = read_json(FIXTURES / "s12/training.json")
    record = attempt("S12", training_run_record, data["gate_publish"], data["snapshot"], data["params"])
    snap = data["snapshot"]
    assert record["allowed"] is True and record["reason"] is None
    assert record["tags"] == {
        "lineage.dataset_name": snap["name"], "lineage.dataset_version": snap["version"],
        "lineage.dataset_sha256": snap["sha256"], "lineage.gate_decision": "PUBLISH",
        "lineage.candidate_id": "cand-20261204",
    }
    assert all(isinstance(v, str) for v in record["tags"].values()), "Tag MLflow luôn là chuỗi"
    assert record["dataset"] == {"name": snap["name"], "digest": snap["sha256"][:16], "context": "training", "rows": 412}
    event = attempt("S12", training_event, record, "run-123", "n20_cancel", "2026-12-04T02:00:00Z")
    validate_full(event)
    assert event["eventType"] == "COMPLETE" and event["job"]["name"] == TRAIN_JOB
    assert event["inputs"][0]["name"] == snap["name"] and event["outputs"] == []
    assert event["inputs"][0]["facets"]["version"]["datasetVersion"] == snap["version"]
    mlflow = event["run"]["facets"]["mlflow"]
    assert {k: mlflow[k] for k in ("runId", "experiment", "datasetDigest")} == {
        "runId": "run-123", "experiment": "n20_cancel", "datasetDigest": snap["sha256"][:16]}
    assert mlflow["_schemaURL"].startswith("https://") and mlflow["_producer"]


def test_s12_mlflow_round_trip(tmp_path):
    pytest.importorskip("mlflow")
    pytest.importorskip("sqlalchemy")
    data = read_json(FIXTURES / "s12/training.json")
    record = attempt("S12", training_run_record, data["gate_publish"], data["snapshot"], data["params"])
    uri = f"sqlite:///{tmp_path / 'mlflow.db'}"
    run_id = attempt("S12", log_to_mlflow, record, uri, "n20_cancel")
    import mlflow

    mlflow.set_tracking_uri(uri)
    run = mlflow.get_run(run_id)
    assert run.data.tags["lineage.dataset_version"] == data["snapshot"]["version"]
    assert run.inputs.dataset_inputs[0].dataset.digest == record["dataset"]["digest"]


def test_s13_exposition_text():
    data = read_json(FIXTURES / "s13/quality.json")
    text = attempt("S13", render_metrics, data["rules"], "WARN", data["finished_at"])
    assert text.endswith("\n") and "NaN" not in text
    lines = text.splitlines()
    for name in ("n20_quality_rule_pass_ratio", "n20_quality_rule_eligible_rows",
                 "n20_quality_batch_action_level", "n20_quality_last_success_timestamp_seconds"):
        assert f"# TYPE {name} gauge" in lines and any(l.startswith(f"# HELP {name} ") for l in lines)
    samples = [l for l in lines if not l.startswith("#")]
    epoch = datetime(2026, 12, 4, 1, 30, tzinfo=timezone.utc).timestamp()
    assert [l.rsplit(" ", 1)[0] for l in samples] == [
        'n20_quality_rule_pass_ratio{dimension="accuracy",rule_id="Q01"}',
        'n20_quality_rule_pass_ratio{dimension="completeness",rule_id="Q03"}',
        'n20_quality_rule_eligible_rows{dimension="validity",rule_id="Q\\"07"}',
        'n20_quality_rule_eligible_rows{dimension="accuracy",rule_id="Q01"}',
        'n20_quality_rule_eligible_rows{dimension="completeness",rule_id="Q03"}',
        "n20_quality_batch_action_level",
        "n20_quality_last_success_timestamp_seconds",
    ]
    values = [float(l.rsplit(" ", 1)[1]) for l in samples]
    assert values == [1.0, 0.9825, 0.0, 412.0, 400.0, 1.0, epoch]


def test_s13_hold_has_no_success_timestamp():
    data = read_json(FIXTURES / "s13/quality.json")
    text = attempt("S13", render_metrics, data["rules"], "HOLD", data["finished_at"])
    assert "n20_quality_batch_action_level 3" in text.splitlines()
    assert "last_success" not in text, "Batch HOLD không được làm mới mốc thành công"


def test_s13_parses_with_prometheus_client():
    parser = pytest.importorskip("prometheus_client.parser")
    data = read_json(FIXTURES / "s13/quality.json")
    text = attempt("S13", render_metrics, data["rules"], "WARN", data["finished_at"])
    families = {f.name: f for f in parser.text_string_to_metric_families(text)}
    assert families["n20_quality_rule_pass_ratio"].type == "gauge"
    labels = [s.labels["rule_id"] for s in families["n20_quality_rule_eligible_rows"].samples]
    assert labels == ['Q"07', "Q01", "Q03"], "Nhãn phải được thoát đúng để parser chuẩn đọc lại được"


def test_s14_contract_retention():
    data = read_json(FIXTURES / "s14/retention.json")
    assert attempt("S14", contract_retention_days, data["contract"]) == {"customers": 1095, "quarantine.orders": 30}
    with pytest.raises(ValueError):
        contract_retention_days(data["bad_unit_contract"])


def test_s14_retention_plan():
    data = read_json(FIXTURES / "s14/retention.json")
    plan = attempt("S14", retention_plan, data["assets"], data["now"])
    assert plan == [
        {"id": "agent_cache", "action": "policy_violation", "expires_at": None},
        {"id": "breach_inc19", "action": "purge", "expires_at": "2026-06-15T00:00:00Z"},
        {"id": "breach_inc20", "action": "policy_violation", "expires_at": None},
        {"id": "breach_open", "action": "policy_violation", "expires_at": None},
        {"id": "customers_2023", "action": "purge", "expires_at": "2026-10-31T00:00:00Z"},
        {"id": "customers_2024", "action": "keep", "expires_at": "2027-06-01T00:00:00Z"},
        {"id": "daily_revenue", "action": "keep", "expires_at": None},
        {"id": "dispute_2022", "action": "retain_legal_hold", "expires_at": "2025-01-09T00:00:00Z"},
        {"id": "quarantine_old", "action": "purge", "expires_at": "2026-10-31T00:00:00Z"},
    ]


def test_s14_dsar_deadlines():
    data = read_json(FIXTURES / "s14/retention.json")
    got = attempt("S14", dsar_deadlines, "delete", "2026-12-30T09:00:00Z", data["holidays"])
    assert got == {"respond_by": "2027-01-05T09:00:00Z", "complete_by": "2027-01-19T09:00:00Z"}, (
        "02 ngày làm việc bỏ qua thứ Bảy, Chủ nhật và ngày nghỉ; xóa trong 20 ngày"
    )
    extended = dsar_deadlines("delete", "2026-12-30T09:00:00Z", data["holidays"], extended=True)
    assert extended["complete_by"] == "2027-02-08T09:00:00Z"
    assert dsar_deadlines("access", "2026-12-04T07:10:00Z") == {
        "respond_by": "2026-12-08T07:10:00Z", "complete_by": "2026-12-14T07:10:00Z"}
    with pytest.raises(ValueError):
        dsar_deadlines("sell", "2026-12-04T07:10:00Z")
