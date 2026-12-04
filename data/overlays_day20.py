from copy import deepcopy
from datetime import datetime, timedelta
from random import Random

from lib.db import REGIONS
from lib.orders_gen import iso
from lib.vn_codes import PROVINCE_CODES

DEFAULT_FAULTS = {
    "conflict": 12, "broken": 10, "bad_status": 15, "bad_amount": 12, "blank_customer": 9,
    "ledger": 20, "snapshot": 8, "late": 60, "phone_note": 60, "email_note": 40,
}


def customers(seed, count):
    random = Random(seed + 1)
    provinces = sorted(PROVINCE_CODES)
    return [
        {"customer_id": f"C-{j:04d}", "full_name": f"Khách mẫu {j:04d}",
         "email": f"n{j:04d}@people.invalid", "phone": f"09{random.randrange(10**8):08d}",
         "national_id": f"{random.choice(provinces)}{random.randrange(10**9):09d}",
         "region": REGIONS[j % len(REGIONS)], "segment": ("retail", "trade")[j % 2]}
        for j in range(count)
    ]


def key(row):
    return row["after"]["order_id"], row["source"]["source_seq"]


def latest(rows, cutoff=None):
    selected = {}
    for row in rows:
        order, seq = key(row)
        if cutoff and row["after"]["event_at"] >= cutoff:
            continue
        if order not in selected or seq > key(selected[order])[1]:
            selected[order] = row
    return selected


def previous_gold(rows, customer_rows, cutoff):
    regions = {row["customer_id"]: row["region"] for row in customer_rows}
    groups = {}
    for receipt in latest(rows, cutoff).values():
        row = receipt["after"]
        if row["status"] != "paid":
            continue
        group = (row["event_at"][:10], regions[row["customer_id"]], row["currency"])
        groups.setdefault(group, [0, 0])
        groups[group][0] += 1
        groups[group][1] += row["amount_vnd"]
    return [dict(cutoff_utc=cutoff, order_date_utc=day, region=region, currency=ccy,
                 row_count=count, amount_vnd=amount)
            for (day, region, ccy), (count, amount) in sorted(groups.items())]


def overlay(rows, customer_rows, seed, cutoff, previous_cutoff, faults=None):
    random = Random(seed + 20)
    faults = DEFAULT_FAULTS if faults is None else faults
    pristine = deepcopy(rows)
    keyed = {key(row): row for row in rows}
    repeated = set()
    seen = set()
    for row in rows:
        index = key(row)
        if index in seen:
            repeated.add(index)
        seen.add(index)
    terminal = latest(rows)
    suitable = sorted((row for row in terminal.values() if key(row) not in repeated), key=key)
    selected = iter(random.sample(suitable, sum(faults.values())))
    ledger = {index: row["after"]["amount_vnd"] for index, row in keyed.items()}
    bad_rows, drift, rejected = [], set(), set()
    for fault, count in faults.items():
        for i in range(count):
            row = next(selected)
            index, after = key(row), row["after"]
            if fault == "conflict":
                changed = deepcopy(row)
                offset = len(rows) + len(bad_rows)
                changed["ingest_id"] = f"orders:{changed['source']['partition']}:{offset}"
                changed["source"]["offset"] = offset
                changed["after"]["amount_vnd"] += 1
                bad_rows.append(changed)
                del ledger[index]
                rejected.add(index)
            elif fault == "broken":
                del row["source"]
                rejected.add(index)
            elif fault == "bad_status":
                after["status"] = ("shipped?", "shipped", "placed")[i % 3]
                rejected.add(index)
            elif fault == "bad_amount":
                after["amount_vnd"] = -1 if i % 2 else str(after["amount_vnd"])
                rejected.add(index)
            elif fault == "blank_customer":
                after["customer_id"] = "" if i % 2 else "  "
                rejected.add(index)
            elif fault == "ledger":
                after["amount_vnd"] += 500
            elif fault == "snapshot":
                drift.add(index[0])
            elif fault == "late":
                row["ingest_ts"] = iso(datetime.fromisoformat(after["event_at"]) + timedelta(seconds=301 + i))
            elif fault == "phone_note":
                after["delivery_note"] = f"Liên hệ +84 9{random.randrange(10**8):08d} khi giao."
            elif fault == "email_note":
                after["delivery_note"] = f"Gửi hoá đơn qua shipping{i}@notes.invalid."
            else:
                raise ValueError(f"Loại lỗi chưa được khai báo {fault}")
    rows.extend(bad_rows)
    snapshot = latest((row for row in pristine if key(row) not in rejected), cutoff)
    states = []
    for order, row in sorted(snapshot.items()):
        status = row["after"]["status"]
        if order in drift:
            status = "pending" if status != "pending" else "paid"
        states.append(dict(order_id=order, cutoff_utc=cutoff, status=status))
    ledger_rows = [dict(order_id=order, source_seq=seq, amount_vnd=amount)
                   for (order, seq), amount in sorted(ledger.items())]
    return ledger_rows, states, previous_gold(pristine, customer_rows, previous_cutoff)
