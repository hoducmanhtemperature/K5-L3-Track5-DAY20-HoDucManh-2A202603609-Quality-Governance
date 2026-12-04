from lib.clock import parse_utc
from lib.db import event_row
from lib.io import read_json, read_jsonl
from lib.paths import FIXTURES
from lib.runevent import NAMESPACE
from lib.types import AccessRequest, ColumnEdge, ColumnRef, Event, Principal

START = parse_utc("2026-12-03T00:00:00Z")
PREVIOUS_CUTOFF = parse_utc("2026-12-03T01:00:00Z")
CUTOFF = parse_utc("2026-12-03T02:00:00Z")


def to_event(raw):
    after = raw["after"]
    return Event(after["order_id"], after.get("customer_id"), after.get("status"),
                 after.get("amount_vnd"), after.get("currency"), parse_utc(after["event_at"]),
                 raw["source"]["source_seq"], raw["ingest_id"], parse_utc(raw["ingest_ts"]),
                 after.get("delivery_note") or "")


def cp1(case="diagnostic"):
    return read_json(FIXTURES / "cp1" / f"{case}.json")


def cp2(case):
    name = "hold/order_events.jsonl" if case in {"hold", "fixture", "good"} else f"{case}.jsonl"
    source = read_jsonl(FIXTURES / "cp2" / name)
    previous = read_json(FIXTURES / "cp2" / "hold" / "gold_previous.json")
    return source, previous


def col(name, field):
    return ColumnRef(NAMESPACE, name, field)


def cp4_edges():
    rows = read_json(FIXTURES / "cp4" / "expected_edges.json")
    return {ColumnEdge(col(*item["source"]), col(*item["target"])) for item in rows}


def cp5():
    principals = [Principal(**row) for row in read_json(FIXTURES / "cp5" / "principals.json")]
    requests = [AccessRequest(**row) for row in read_jsonl(FIXTURES / "cp5" / "access_requests.jsonl")]
    rows = read_jsonl(FIXTURES / "cp5" / "orders.jsonl")
    return {p.principal_id: p for p in principals}, requests, [event_row(to_event(row)) for row in rows]
