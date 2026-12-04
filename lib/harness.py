from collections import Counter
from dataclasses import asdict
from datetime import timedelta
from hashlib import sha256
from pathlib import Path
import re

import lab_api as api
from lib import db, fixtures
from lib.clock import parse_utc, run_id
from lib.contracts import load_ci_inputs
from lib.day19 import dataset_version
from lib.gateway_db import SpyConnection
from lib.io import canonical, read_csv, read_json, read_jsonl, read_yaml, write_json, write_jsonl
from lib.junit import write_junit
from lib.paths import CONTRACTS, FIXTURES, ROOT
from lib.runevent import NAMESPACE
from lib.silver_rules import group_by_key, latest_by_seq
from lib.types import ColumnEdge, DatasetRef, RuleSpec, RunContext


def quality(con, scopes, ledger, snapshot):
    sql = (ROOT / "starter/sql/quality.sql").read_text(encoding="utf-8-sig")
    if re.search(r"^-- TODO CP1:", sql, re.M):
        raise NotImplementedError("TODO CP1: quality.sql")
    sections = re.split(r"^-- (Q0[1-6])[ \t]*\n", sql, flags=re.M)
    queries = dict(zip(sections[1::2], sections[2::2]))
    db.replace_rows(con, "ledger", db.LEDGER_SCHEMA, ledger)
    db.replace_rows(con, "status_snapshot", db.STATUS_SCHEMA, snapshot)
    results = []
    for rule in (RuleSpec(**item) for item in read_yaml(CONTRACTS / "quality_rules.yaml")):
        rows = scopes[rule.rule_id]
        db.replace_rows(con, "scope", db.EVENT_SCHEMA, rows)
        denominator = len({row["unit_id"] for row in rows})
        bad_ids = [row[0] for row in con.execute(queries[rule.rule_id]).fetchall()]
        results.append(api.summarize_rule(rule, denominator, bad_ids))
    return results


def measure_quality(case="diagnostic"):
    data = fixtures.cp1(case)
    with db.database() as con:
        return quality(con, **data)


def raw_reference(index):
    return f"order_events.jsonl#L{index}"


def bronze(raws, batch):
    rows, quarantined, locations = [], [], {}
    for lineno, raw in enumerate(raws, 1):
        ingest = raw.get("ingest_id") if isinstance(raw, dict) else None
        ingest = ingest if isinstance(ingest, str) and ingest else f"line-{lineno}"
        locations[ingest] = raw_reference(lineno)
        code = api.validate_envelope(raw)
        if code is None:
            rows.append(fixtures.to_event(raw))
        else:
            quarantined.append(quarantine("BRONZE_ENVELOPE", code, ingest, locations, batch))
    return rows, quarantined, locations


def quarantine(rule, code, ingest, locations, batch):
    job = "validate_envelope" if rule == "BRONZE_ENVELOPE" else "normalize_orders"
    return dict(rule_id=rule, run_id=run_id(batch, job), batch_id=batch, ingest_id=ingest,
                code=code, raw_ref=locations[ingest])


def store_silver(con, history, people, batch):
    regions = {row["customer_id"]: row["region"] for row in people}
    def convert(items):
        return [db.event_row(event, region=regions.get(event.customer_id),
                             run_id=run_id(batch, "normalize_orders")) for event in items]
    db.replace_rows(con, "silver.history", db.EVENT_SCHEMA, convert(history))
    db.replace_rows(con, "silver.orders", db.EVENT_SCHEMA, convert(latest_by_seq(history)))
    return convert


def stage(con, candidate_id, cutoff, rows):
    before = db.pointer(con)
    db.store_candidate(con, candidate_id, cutoff, rows)
    result = api.reconcile(con, candidate_id, cutoff)
    summary = con.execute("SELECT coalesce(sum(row_count), 0), coalesce(sum(amount_vnd), 0) "
                          "FROM gold.candidate").fetchone()
    changed = db.publish(con, candidate_id, result.decision)
    return asdict(result) | dict(pointer_before=before, pointer_after=db.pointer(con),
                                rows=summary[0], amount_vnd=summary[1], pointer_changed=changed)


def fixture_gate(case, work):
    raw, previous = fixtures.cp2(case)
    batch = "deck" if case in {"fixture", "hold", "good"} else case
    events, rejected, locations = bronze(raw, batch)
    dedup = api.deduplicate(events)
    rejected.extend(quarantine("SILVER_CONFLICT", "PAYLOAD_CONFLICT", ingest, locations, batch)
                    for ingest in dedup.quarantined_ids)
    people = read_json(FIXTURES / "cp5/customers.json") + [{"customer_id": "C-0039", "region": "NORTH"}]
    with db.database(work / "lab.duckdb") as con:
        db.init_store(con, previous, fixtures.START, bool(rejected))
        persist_quarantine(con, rejected)
        convert = store_silver(con, dedup.kept, people, batch)
        latest = latest_by_seq(dedup.kept)
        result = {
            "silver_O1042_vnd": next((e.amount_vnd for e in latest if e.order_id == "O-1042"), None),
            "silver_rows": len(latest), "replay": dedup.replayed_ids, "quarantine": rejected,
            "previous": previous, "silver": convert(latest),
        }
        if case in {"fixture", "hold"}:
            result["hold"] = stage(con, "gold-naive", fixtures.CUTOFF, convert(events))
        if case != "hold":
            result["good"] = stage(con, "gold-c0200", fixtures.CUTOFF, convert(latest))
            if result["good"]["decision"] == "PUBLISH":
                result["rerun_pointer_changes"] = stage(
                    con, "gold-c0200", fixtures.CUTOFF, convert(latest))["pointer_changed"]
        decision = result["good" if "good" in result else "hold"]["decision"]
    return result | {"decision": decision}


def persist_quarantine(con, rows):
    columns = ("rule_id", "run_id", "batch_id", "ingest_id", "code", "raw_ref")
    db.replace_rows(con, "quarantine.receipts", dict.fromkeys(columns, "VARCHAR"), rows)


def integration(data_dir, work, *, batch="integration"):
    raw = read_jsonl(data_dir / "order_events.jsonl")
    people = read_csv(data_dir / "customers.csv")
    ledger = read_csv(data_dir / "payments_ledger.csv")
    snapshot = read_csv(data_dir / "order_status_snapshot.csv")
    previous = read_csv(data_dir / "gold_previous.csv")
    start = parse_utc(min(item["after"]["event_at"][:10] for item in raw
                          if isinstance(item, dict) and item.get("after", {}).get("event_at"))
                      + "T00:00:00Z")
    cutoff = parse_utc(snapshot[0]["cutoff_utc"])
    events, rejected, locations = bronze(raw, batch)
    dedup = api.deduplicate(events)
    rejected.extend(quarantine("SILVER_CONFLICT", "PAYLOAD_CONFLICT", ingest, locations, batch)
                    for ingest in dedup.quarantined_ids)

    def quality_rows(items, unit):
        return [db.event_row(e, unit=unit(e), cutoff=cutoff) for e in items]

    def sequence_unit(e):
        return f"{e.order_id}/{e.source_seq}"

    groups = group_by_key(events)
    # Conflicting groups retain one comparison unit in the intake evidence.
    representatives = [min(items, key=lambda e: (e.ingest_ts, e.ingest_id))
                       for _, items in sorted(groups.items())]
    receipts = quality_rows(events, lambda e: e.ingest_id)
    with db.database(work / "lab.duckdb") as con:
        row_scopes = dict.fromkeys(("Q01", "Q02", "Q03", "Q04", "Q05", "Q06"), [])
        row_scopes.update({"Q03": receipts, "Q04": receipts})
        row_rules = quality(con, row_scopes, ledger, snapshot)
        row_invalid = set()
        for item in row_rules[2:4]:
            row_invalid.update(item.bad_ids)
            rejected.extend(quarantine(item.rule_id, "ROW_QUALITY", ingest, locations, batch)
                            for ingest in item.bad_ids)
        history = [e for e in dedup.kept if e.ingest_id not in row_invalid]
        latest = latest_by_seq(history)
        quality_results = quality(con, {
            "Q01": quality_rows((e for e in representatives if e.ingest_id not in row_invalid),
                                sequence_unit),
            "Q02": quality_rows(latest, lambda e: e.order_id),
            "Q03": receipts, "Q04": receipts, "Q05": quality_rows(events, sequence_unit),
            "Q06": receipts,
        }, ledger, snapshot)
        bad_keys = set(quality_results[0].bad_ids)
        bad_orders = set(quality_results[1].bad_ids)
        usable = [e for e in history if sequence_unit(e) not in bad_keys and e.order_id not in bad_orders]
        for event in history:
            if sequence_unit(event) in bad_keys:
                rejected.append(quarantine("Q01", "ACCURACY_MISMATCH", event.ingest_id, locations, batch))
            if event.order_id in bad_orders:
                rejected.append(quarantine("Q02", "STATUS_MISMATCH", event.ingest_id, locations, batch))

        # Recovery is a separate publish attempt after removing blocking defects.
        structural_hold = any(row["rule_id"] in {"BRONZE_ENVELOPE", "SILVER_CONFLICT"}
                              for row in rejected)
        blocked = structural_hold or api.decide_action(quality_results) == "HOLD"
        db.init_store(con, previous, start, blocked)
        persist_quarantine(con, rejected)
        convert = store_silver(con, history, people, batch)
        naive = stage(con, "gold-naive", cutoff, convert([
            e for e in events if e.ingest_id not in row_invalid
        ]))
        db.init_store(con, previous, start)
        convert = store_silver(con, usable, people, f"{batch}-recovery" if blocked else batch)
        clean = latest_by_seq(usable)
        good = stage(con, "gold-candidate", cutoff, convert(clean))
        groups_gold = db.records(con, "SELECT * EXCLUDE (candidate_id) FROM gold.candidate ORDER BY ALL")
        counts = {
            "envelopes": len(raw), "orders": len({e.order_id for e in events}), "customers": len(people),
            "silver_rows_before_recovery": len(latest), "silver_rows": len(clean),
            "replays": len(dedup.replayed_ids), "quarantine": len(rejected),
            "quarantine_by_rule": dict(sorted(Counter(row["rule_id"] for row in rejected).items())),
            "quality": {r.rule_id: {"bad": len(r.bad_ids), "eligible": r.eligible_count,
                                   "action": r.action, "outcome": r.outcome} for r in quality_results},
            "late_receipt_notice": "WARN" if quality_results[5].bad_ids else "PASS",
            "naive_decision": naive["decision"], "silver_decision": good["decision"],
            "gold_rows": good["rows"], "gold_amount_vnd": good["amount_vnd"],
            "gold_groups": len(groups_gold), "publish_count": int(good["pointer_changed"]),
            "content_sha256": sha256(canonical(groups_gold).encode()).hexdigest(),
        }
    return {"counts": counts, "quality": quality_results, "quarantine": rejected,
            "hold": naive, "good": good, "intake_action": api.decide_action(quality_results)}


def ci_matrix(out):
    fixture = FIXTURES / "cp3"
    cases = {
        "minor_rename": ("minor_rename", "empty"),
        "major_unapproved": ("major", "empty"),
        "major_approved": ("major", "approved"),
    }
    outcomes = {}
    for case, (candidate, approval) in cases.items():
        outcomes[case] = api.contract_gate(*load_ci_inputs(
            CONTRACTS / "orders.odcs.yaml", fixture / f"{candidate}.odcs.yaml",
            fixture / "status_migration.json", fixture / f"approvals.{approval}.json",
            CONTRACTS / "ownership.yaml", fixture / "orders_v2.jsonl",
        ))
    write_json(out / "summary.json", outcomes)
    write_junit(out / "results.xml", outcomes)
    return outcomes


def lineage(case, *, manifest=None, hold=False, rows=None, silver_out=None):
    if manifest is None:
        manifest = read_json(FIXTURES / "day19_run_manifest.json")
    expected = fixtures.cp4_edges()
    order_edges = {ColumnEdge(fixtures.col("bronze.order_events", "after.status"),
                              fixtures.col("silver.orders", "status"))}
    view_edges = {ColumnEdge(fixtures.col("silver.orders", "status"),
                             fixtures.col("serving.orders_agent", "order_status"))}
    version = dataset_version(manifest, "bronze.order_events")
    bronze_ref, silver, gold, serving = [
        DatasetRef(NAMESPACE, name, version if name == "bronze.order_events" else None)
        for name in ("bronze.order_events", "silver.orders", "gold.orders", "serving.orders_agent")
    ]
    events = read_jsonl(FIXTURES / "cp4" / "ingest_events.jsonl") if case == "full" else []
    time = fixtures.CUTOFF
    for job, inputs, outputs, edges in (
        ("normalize_orders", [bronze_ref], [silver], order_edges),
        ("publish_gold", [silver], [gold], set()),
        ("serve_orders_agent", [silver], [serving], view_edges),
    ):
        identifier = run_id("hold" if hold else case, job)
        events.append(api.build_run_event(RunContext(identifier, job, time), "START", inputs, outputs, []))
        terminal = "FAIL" if hold and job == "publish_gold" else "COMPLETE"
        time += timedelta(seconds=1)
        events.append(api.build_run_event(RunContext(identifier, job, time), terminal, inputs, outputs,
                                          sorted(edges)))
        time += timedelta(seconds=1)
        if job == "normalize_orders" and silver_out is not None:
            for row in rows:
                silver_out.append(row | {"_ol_run_id": identifier})
    observed_ids = {event["run"]["runId"] for event in events}
    return events, [
        api.trace_impact(events, fixtures.col(*origin), observed_ids, expected)
        for origin in (("source.orders", "status"), ("bronze.order_events", "after.status"))
    ]


def redact_note(text):
    for span in reversed(api.find_pii_spans(text)):
        text = text[:span.start] + f"[{span.type}]" + text[span.end:]
    return text


def access(rows=None, people=None, principals=None, requests=None):
    sql = (ROOT / "starter/sql/orders_agent.sql").read_text(encoding="utf-8-sig")
    if re.search(r"^-- TODO CP5:", sql, re.M):
        raise NotImplementedError("TODO CP5: orders_agent.sql")
    fixture_principals, fixture_requests, fixture_rows = fixtures.cp5()
    rows = fixture_rows if rows is None else rows
    people = read_json(FIXTURES / "cp5/customers.json") if people is None else people
    principals = fixture_principals if principals is None else principals
    requests = fixture_requests if requests is None else requests
    audit, served, sql_calls = [], {}, {}
    with db.database() as con:
        con.execute("CREATE SCHEMA silver; CREATE SCHEMA serving; CREATE SCHEMA audit")
        db.replace_rows(con, "customers", db.CUSTOMER_SCHEMA, people)
        safe_rows = [row | {"delivery_note": redact_note(row.get("delivery_note") or "")} for row in rows]
        db.replace_rows(con, "silver.orders", db.EVENT_SCHEMA, safe_rows)
        con.execute(sql)
        spy = SpyConnection(con)
        for request in requests:
            principal = principals.get(request.principal_id)
            decision = api.decide(principal, request)
            n_calls = len(spy.calls)
            response = api.read_orders(spy, decision)
            served[request.request_id] = response
            sql_calls[request.request_id] = len(spy.calls) - n_calls
            # Request-controlled fields are logged only as bounded vocabulary.
            audit.append(dict(
                request_id=request.request_id, event_time=fixtures.CUTOFF,
                principal_id=principal.principal_id if principal else "unknown",
                action=request.action if request.action in ("read", "write") else "other",
                resource=request.resource if request.resource in ("orders_agent", "silver.orders",
                                                                  "customers") else "other",
                region=request.region if request.region in db.REGIONS else None,
                decision="ALLOW" if decision.allow else "DENY", reason=decision.reason,
                row_count=len(response),
            ))
        db.replace_rows(con, "audit.access", {key: "VARCHAR" for key in audit[0]} if audit else {
            "request_id": "VARCHAR"}, audit)
    return audit, served, sql_calls


def pii_metrics(cases):
    tp, fp, fn = 0, 0, 0
    errors = []
    for row in cases:
        got = {(span.start, span.end, span.type) for span in api.find_pii_spans(row["text"])}
        expected = {(span["start"], span["end"], span["type"]) for span in row["spans"]}
        tp += len(got & expected)
        fp += len(got - expected)
        fn += len(expected - got)
        if got != expected:
            errors.append(row["id"])
    return dict(tp=tp, fp=fp, fn=fn, precision=tp / (tp + fp) if tp + fp else 0,
                recall=tp / (tp + fn) if tp + fn else 0, errors=errors)


def baseline():
    orders = read_jsonl(FIXTURES / "o1042/order_events.jsonl")
    people = read_json(FIXTURES / "cp5/customers.json")
    return {"gold_O1042_vnd": sum(row["after"]["amount_vnd"] for row in orders
                                   if row["after"]["status"] == "paid"),
            "uncontrolled_read": {"table": "customers", "principal": "agent_north",
                                  "row_count": len(people), "raw_pii_columns": ["email", "phone", "national_id"]}}


def lineage_evidence(out, gate):
    from lib.results import write_lineage
    for case in ("deck", "full", "hold"):
        silver = []
        events, impacts = lineage(case, hold=case == "hold", rows=gate["silver"], silver_out=silver)
        write_lineage(out / case, events, impacts, silver)


def everything(out: Path, work: Path, data_dir: Path):
    write_json(out / "baseline.json", baseline())
    gate = fixture_gate("fixture", work / "fixture")
    write_json(out / "gate.json", gate)
    dataset = integration(data_dir, work / "integration")
    write_json(out / "quality.json", {"clean": measure_quality("clean"), "diagnostic": measure_quality(),
                                      "integration": dataset["quality"],
                                      "intake_action": dataset["intake_action"],
                                      "late_receipt_notice": dataset["counts"]["late_receipt_notice"]})
    write_json(out / "integration.json", dataset["counts"])
    write_jsonl(out / "quarantine.jsonl", dataset["quarantine"])
    ci_matrix(out / "ci")
    lineage_evidence(out / "lineage", gate)
    metrics = pii_metrics(read_jsonl(FIXTURES / "pii/vn_pii_public.jsonl"))
    audit, served, calls = access()
    write_json(out / "pii.json", metrics)
    write_jsonl(out / "audit.jsonl", audit)
    write_json(out / "access.json", {"rows": served, "sql_calls": calls})
    return gate["decision"] == dataset["good"]["decision"] == "PUBLISH"
