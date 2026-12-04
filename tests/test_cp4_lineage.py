from collections import defaultdict
from copy import deepcopy

from lab_api import trace_impact
from lib.db import event_row
from lib.fixtures import col, cp4_edges, to_event
from lib.harness import lineage
from lib.io import read_json, read_jsonl
from lib.paths import FIXTURES
from lib.runevent import validate


def test_events_valid_against_schema():
    events, _ = lineage("full")
    for event in events:
        validate(event)


def test_start_then_single_terminal_event():
    events, _ = lineage("deck")
    runs = defaultdict(list)
    for event in events:
        runs[event["run"]["runId"]].append(event["eventType"])
    assert len(runs) == 3 and all(states == ["START", "COMPLETE"] for states in runs.values()), (
        "Mỗi run cần START và đúng một terminal event"
    )


def test_ol_run_id_matches_normalize_run(tmp_path):
    rows = [event_row(to_event(read_jsonl(FIXTURES / "o1042/order_events.jsonl")[1]))]
    out = []
    events, _ = lineage("deck", rows=rows, silver_out=out)
    run = next(e["run"]["runId"] for e in events if e["job"]["name"] == "normalize_orders")
    assert {row["_ol_run_id"] for row in out} == {run}, "Silver cần trỏ run normalize_orders"


def test_hold_emits_fail_without_gold_output():
    events, _ = lineage("hold", hold=True)
    gold = [e for e in events if e["job"]["name"] == "publish_gold"]
    assert [e["eventType"] for e in gold] == ["START", "FAIL"] and not gold[1]["outputs"], (
        "HOLD cần FAIL và bỏ output Gold"
    )


def test_normalize_input_carries_day19_version():
    def version(events):
        event = next(e for e in events if e["job"]["name"] == "normalize_orders")
        return event["inputs"][0]["facets"]["version"]["datasetVersion"]

    events, _ = lineage("deck")
    assert version(events) == "delta:14", "Thiếu phiên bản Delta từ manifest"
    manifest = read_json(FIXTURES / "day19_run_manifest.json")
    manifest["inputs"] = [manifest["inputs"][1]]
    events, _ = lineage("deck", manifest=manifest)
    assert version(events) == "iceberg:7051234567890123456", "Cần lưu chính xác ID Iceberg 64 bit"
    upstream = read_json(FIXTURES / "cp4/day19_upstream_manifest.json")
    events, _ = lineage("deck", manifest=upstream)
    assert version(events) == "delta:14", "Đọc bản bàn giao Day 19 dùng Silver"


def test_deck_case_coverage_2_of_3_possible_impact():
    events, (source, bronze) = lineage("deck")
    assert len(events) == 6 and source.coverage == "2/3", "Ca deck cần độ phủ 2/3"
    target = "serving.orders_agent/order_status"
    assert source.impacts[target] == "POSSIBLE_IMPACT", "Cạnh nguồn còn thiếu nên impact có thể xảy ra"
    assert bronze.impacts[target] == "CONFIRMED_IMPACT", "Đường từ Bronze đã quan sát được"


def test_full_case_coverage_3_of_3_confirmed():
    events, (source, _) = lineage("full")
    assert len(events) == 8 and source.coverage == "3/3", "Ca full cần độ phủ 3/3"
    assert source.impacts["serving.orders_agent/order_status"] == "CONFIRMED_IMPACT", "Sai impact"


def test_duplicate_edges_counted_once():
    events, _ = lineage("full")
    terminal = deepcopy(events[-1])
    edge = terminal["outputs"][0]["facets"]["columnLineage"]["fields"]["order_status"]["inputFields"]
    edge.append(edge[0])
    changed = [*events[:-1], terminal]
    impact = trace_impact(changed, col("source.orders", "status"),
                          {e["run"]["runId"] for e in changed}, cp4_edges())
    assert len(impact.observed_edges) == 3 and impact.coverage == "3/3", "Khử cạnh trùng"
