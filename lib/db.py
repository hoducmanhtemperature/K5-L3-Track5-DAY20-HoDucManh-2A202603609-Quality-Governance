from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path

import duckdb

from lib.io import canonical

REGIONS = ("NORTH", "CENTRAL", "SOUTH")
STATUSES = ("pending", "paid", "cancelled", "refunded")


def connect(path=":memory:"):
    if path != ":memory:":
        Path(path).parent.mkdir(parents=True, exist_ok=True)
    return duckdb.connect(str(path), config={"memory_limit": "256MB", "threads": 2,
                                             "autoload_known_extensions": False,
                                             "autoinstall_known_extensions": False})


@contextmanager
def database(path=":memory:"):
    con = connect(path)
    try:
        yield con
    finally:
        con.close()


def records(con, sql, parameters=None):
    cursor = con.execute(sql, parameters or [])
    keys = [field[0] for field in cursor.description]
    return [dict(zip(keys, (value.replace(tzinfo=timezone.utc)
                            if isinstance(value, datetime) else value for value in row)))
            for row in cursor.fetchall()]


def utc_timestamp(value):
    # Store UTC as TIMESTAMP to avoid implicit ICU installation on clean laptops.
    if value.tzinfo is None:
        raise ValueError("Cần mốc UTC có múi giờ")
    return value.astimezone(timezone.utc).replace(tzinfo=None)


def replace_rows(con, name, schema, rows):
    # All table names and schemas come from static harness code.
    projection = ", ".join(
        f"try_cast(json_extract_string(value, '$.{column}') AS {dtype}) AS {column}"
        for column, dtype in schema.items()
    )
    con.execute(f"CREATE OR REPLACE TABLE {name} AS SELECT {projection} FROM json_each(?::JSON)",
                [canonical(rows)])


EVENT_SCHEMA = {
    "unit_id": "VARCHAR", "order_id": "VARCHAR", "source_seq": "BIGINT",
    "customer_id": "VARCHAR", "status": "VARCHAR", "amount_vnd": "BIGINT",
    "amount_is_integer": "BOOLEAN", "currency": "VARCHAR", "event_at": "TIMESTAMP",
    "ingest_ts": "TIMESTAMP", "ingest_id": "VARCHAR", "cutoff_utc": "TIMESTAMP",
    "delivery_note": "VARCHAR", "region": "VARCHAR", "_ol_run_id": "VARCHAR",
}
LEDGER_SCHEMA = {"order_id": "VARCHAR", "source_seq": "BIGINT", "amount_vnd": "BIGINT"}
STATUS_SCHEMA = {"order_id": "VARCHAR", "cutoff_utc": "TIMESTAMP", "status": "VARCHAR"}
CUSTOMER_SCHEMA = {key: "VARCHAR" for key in (
    "customer_id", "full_name", "email", "phone", "national_id", "region", "segment")}
GROUP_SCHEMA = {"cutoff_utc": "TIMESTAMP", "order_date_utc": "DATE", "region": "VARCHAR",
                "currency": "VARCHAR", "row_count": "BIGINT", "amount_vnd": "BIGINT"}


def event_row(event, *, unit=None, cutoff=None, region=None, run_id=None):
    integer = type(event.amount_vnd) is int and -(2**63) <= event.amount_vnd < 2**63
    return {
        "unit_id": unit if unit is not None else event.ingest_id,
        "order_id": event.order_id, "source_seq": event.source_seq,
        "customer_id": event.customer_id, "status": event.status,
        "amount_vnd": event.amount_vnd if integer else None, "amount_is_integer": integer,
        "currency": event.currency, "event_at": event.event_at, "ingest_ts": event.ingest_ts,
        "ingest_id": event.ingest_id, "cutoff_utc": cutoff, "delivery_note": event.delivery_note,
        "region": region, "_ol_run_id": run_id,
    }


def init_store(con, previous, start, upstream_hold=False):
    for schema in ("bronze", "silver", "gold", "quarantine", "serving", "audit"):
        con.execute(f"CREATE SCHEMA IF NOT EXISTS {schema}")
    replace_rows(con, "gold.previous", GROUP_SCHEMA, previous)
    con.execute("""
        CREATE TABLE IF NOT EXISTS gold.snapshots AS
        SELECT 'gold-prev' snapshot_id, * FROM gold.previous;
        CREATE TABLE IF NOT EXISTS gold.versions (snapshot_id VARCHAR PRIMARY KEY);
        INSERT OR IGNORE INTO gold.versions VALUES ('gold-prev');
        CREATE TABLE IF NOT EXISTS gold.current_snapshot AS SELECT 'gold-prev' snapshot_id;
        CREATE TABLE IF NOT EXISTS gold.batch (start_utc TIMESTAMP, upstream_hold BOOLEAN);
        CREATE TABLE IF NOT EXISTS gold.candidate_registry (candidate_id VARCHAR PRIMARY KEY,
                                                          cutoff_utc TIMESTAMP NOT NULL);
        CREATE TABLE IF NOT EXISTS quarantine.receipts
            (rule_id VARCHAR, run_id VARCHAR, batch_id VARCHAR, ingest_id VARCHAR,
             code VARCHAR, raw_ref VARCHAR);
    """)
    con.execute("DELETE FROM gold.batch")
    con.execute("INSERT INTO gold.batch VALUES (?, ?)", [utc_timestamp(start), upstream_hold])


def aggregate_sql(source, *, filtered=False):
    scope = source if filtered else f"{source}, gold.batch"
    return f"""
        SELECT ?::TIMESTAMP cutoff_utc, event_at::DATE order_date_utc,
               region, currency, count(*) row_count, sum(amount_vnd)::BIGINT amount_vnd
        FROM {scope}
        WHERE status = 'paid' AND event_at >= start_utc AND event_at < ?::TIMESTAMP
        GROUP BY ALL
    """


def store_candidate(con, candidate_id, cutoff, rows):
    replace_rows(con, "gold.candidate_orders", EVENT_SCHEMA, rows)
    con.execute("INSERT OR REPLACE INTO gold.candidate_registry VALUES (?, ?)",
                [candidate_id, utc_timestamp(cutoff)])
    con.execute(f"""
        CREATE OR REPLACE TABLE gold.candidate AS
        SELECT ? candidate_id, * FROM ({aggregate_sql('gold.candidate_orders')})
    """, [candidate_id, utc_timestamp(cutoff), utc_timestamp(cutoff)])


def _expected_orders(con, cutoff):
    con.execute("""
        CREATE OR REPLACE TEMP TABLE orders_at_cutoff AS
        SELECT * FROM silver.history, gold.batch
        WHERE event_at >= start_utc AND event_at < ?::TIMESTAMP
        QUALIFY row_number() OVER (PARTITION BY order_id ORDER BY source_seq DESC, ingest_ts, ingest_id) = 1
    """, [utc_timestamp(cutoff)])


def compare_groups(con, candidate_id, cutoff):
    upstream_hold = con.execute("SELECT upstream_hold FROM gold.batch").fetchone()[0]
    if upstream_hold:
        return True, 0, []
    _expected_orders(con, cutoff)
    count = con.execute("SELECT count(*) FROM orders_at_cutoff").fetchone()[0]
    registry = con.execute("SELECT cutoff_utc FROM gold.candidate_registry WHERE candidate_id = ?",
                           [candidate_id]).fetchone()
    if not registry or registry[0] != utc_timestamp(cutoff):
        return False, count, [{"reason": "CUTOFF_MISMATCH"}]
    groups = records(con, f"""
        WITH expected AS ({aggregate_sql('orders_at_cutoff', filtered=True)}),
        proposed AS (SELECT * FROM gold.candidate WHERE candidate_id = ?)
        SELECT coalesce(e.cutoff_utc, p.cutoff_utc) cutoff_utc,
               coalesce(e.order_date_utc, p.order_date_utc) order_date_utc,
               coalesce(e.region, p.region) region, coalesce(e.currency, p.currency) currency,
               e.row_count silver_rows, p.row_count candidate_rows,
               e.amount_vnd silver_vnd, p.amount_vnd candidate_vnd
        FROM expected e FULL JOIN proposed p USING (cutoff_utc, order_date_utc, region, currency)
        WHERE e.row_count IS DISTINCT FROM p.row_count OR e.amount_vnd IS DISTINCT FROM p.amount_vnd
        ORDER BY 1, 2, 3, 4
    """,
        [utc_timestamp(cutoff), utc_timestamp(cutoff), candidate_id])
    return False, count, groups


def compare_orders(con, candidate_id, cutoff):
    _expected_orders(con, cutoff)
    return records(con, """
        WITH e AS (SELECT order_id, amount_vnd FROM orders_at_cutoff WHERE status = 'paid'),
        p AS (SELECT order_id, sum(amount_vnd)::BIGINT amount_vnd FROM gold.candidate_orders
              WHERE status = 'paid' AND event_at >= (SELECT start_utc FROM gold.batch)
              AND event_at < (SELECT cutoff_utc FROM gold.candidate_registry WHERE candidate_id = ?)
              GROUP BY order_id)
        SELECT coalesce(e.order_id, p.order_id) order_id,
               e.amount_vnd silver_vnd, p.amount_vnd candidate_vnd
        FROM e FULL JOIN p USING (order_id)
        WHERE e.amount_vnd IS DISTINCT FROM p.amount_vnd ORDER BY 1
    """, [candidate_id])


def pointer(con):
    return con.execute("SELECT snapshot_id FROM gold.current_snapshot").fetchone()[0]


def publish(con, candidate_id, decision):
    if decision != "PUBLISH":
        return False
    con.execute("BEGIN TRANSACTION")
    try:
        changed = pointer(con) != candidate_id
        exists = con.execute("SELECT count(*) FROM gold.versions WHERE snapshot_id = ?",
                             [candidate_id]).fetchone()[0]
        if exists:
            different = con.execute("""
                WITH old AS (SELECT * EXCLUDE (snapshot_id) FROM gold.snapshots WHERE snapshot_id = ?),
                     new AS (SELECT * EXCLUDE (candidate_id) FROM gold.candidate WHERE candidate_id = ?)
                SELECT count(*) FROM ((SELECT * FROM old EXCEPT ALL SELECT * FROM new)
                                     UNION ALL (SELECT * FROM new EXCEPT ALL SELECT * FROM old))
            """, [candidate_id, candidate_id]).fetchone()[0]
            if different:
                raise ValueError("Snapshot đã công bố có nội dung khác")
        else:
            con.execute("INSERT INTO gold.versions VALUES (?)", [candidate_id])
            con.execute("INSERT INTO gold.snapshots SELECT * FROM gold.candidate WHERE candidate_id = ?",
                        [candidate_id])
        if changed:
            con.execute("UPDATE gold.current_snapshot SET snapshot_id = ?", [candidate_id])
        con.execute("COMMIT")
        return changed
    except BaseException:
        con.execute("ROLLBACK")
        raise
