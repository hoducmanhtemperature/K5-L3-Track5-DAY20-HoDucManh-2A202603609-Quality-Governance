# vendored from _shared/orders/gen_orders.py v1.0.0 sha256=b02aca1ff5e1ba93fe561c44859a8397a306f450682280478c804fbcc3d6e04a
# SHA-256 is computed over the exact UTF-8 bytes following the vendoring header.
from copy import deepcopy
from datetime import date, datetime, time, timedelta, timezone
from math import ceil
from random import Random


def iso(value):
    return value.isoformat().replace("+00:00", "Z")


def envelope(order_id, customer_id, status, amount, event_at, ingest_ts, seq,
             ingest_id, offset, partition=0, op="u"):
    return {
        "op": op, "after": {"order_id": order_id, "customer_id": customer_id,
                            "status": status, "amount_vnd": amount,
                            "currency": "VND", "event_at": event_at, "delivery_note": ""},
        "source": {"db": "office", "table": "orders", "source_seq": seq,
                   "partition": partition, "offset": offset},
        "ingest_id": ingest_id, "ingest_ts": ingest_ts,
    }


def generate(seed, orders, days, customers, start: date, replays, *, refunded=True,
             latest_only=False):
    """Generate a reproducible event log and its receipt-level replay."""
    if not (0 < orders <= 100000 and days > 0 and 0 < customers <= 10000 and 0 <= replays <= orders):
        raise ValueError("Số đơn, số ngày, số khách hoặc số replay ngoài phạm vi")
    random = Random(seed)
    events, latest = [], []
    for i in range(orders):
        j = i % customers
        day = start + timedelta(days=i // ceil(orders / days))
        stamp = datetime.combine(day, time(8), tzinfo=timezone.utc) + timedelta(minutes=i % 143)
        paid = 120000 + 1000 * (i % 200)
        state = [("pending", 100000 + 1000 * (i % 200))]
        state.append(("cancelled" if i % 10 == 3 else "paid", paid))
        if refunded and i % 20 == 7:
            state.append(("refunded", paid))
        for seq, (status, amount) in enumerate(state, 1):
            if latest_only and seq != len(state):
                continue
            event_time = stamp + timedelta(minutes=seq)
            events.append(envelope(f"O-{i:05d}", f"C-{j:04d}", status, amount, iso(event_time),
                                   iso(event_time + timedelta(seconds=random.randint(1, 180))),
                                   seq, "", 0, i % 3, "c" if seq == 1 else "u"))
        latest.append(events[-1])
    for original in random.sample(latest, replays):
        duplicate = deepcopy(original)
        stamp = datetime.fromisoformat(duplicate["ingest_ts"])
        duplicate["ingest_ts"] = iso(stamp + timedelta(seconds=15))
        events.append(duplicate)
    random.shuffle(events)
    for offset, event in enumerate(events):
        event["source"]["offset"] = offset
        event["ingest_id"] = f"orders:{event['source']['partition']}:{offset}"
    return events
