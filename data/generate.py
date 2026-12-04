import argparse
import csv
import sys
from datetime import date, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from data.overlays_day20 import customers, overlay
from lib.io import write_jsonl
from lib.orders_gen import generate


def generate_dataset(out, seed=20, orders=2000, days=14, count=1000, start=date(2026, 12, 1),
                     replays=150, overlay_mode="day20", refunded=True, faults=None):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    clean = overlay_mode == "none"
    rows = generate(seed, orders, days, count, start, replays, refunded=refunded, latest_only=clean)
    people = customers(seed, count)
    cutoff = f"{start + timedelta(days=days)}T00:00:00Z"
    previous_cutoff = f"{start + timedelta(days=days-1)}T00:00:00Z"
    ledger, states, gold = overlay(rows, people, seed, cutoff, previous_cutoff,
                                   {} if clean else faults)
    write_jsonl(out / "order_events.jsonl", rows)
    for name, fields, values in (
        ("payments_ledger", "order_id source_seq amount_vnd", ledger),
        ("order_status_snapshot", "order_id cutoff_utc status", states),
        ("customers", "customer_id full_name email phone national_id region segment", people),
        ("gold_previous", "cutoff_utc order_date_utc region currency row_count amount_vnd", gold),
    ):
        with (out / f"{name}.csv").open("w", encoding="utf-8", newline="") as stream:
            writer = csv.DictWriter(stream, fields.split(), lineterminator="\n")
            writer.writeheader()
            writer.writerows(values)


def main():
    parser = argparse.ArgumentParser(description="Sinh dữ liệu orders tổng hợp theo seed")
    parser.add_argument("--seed", type=int, default=20)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--orders", type=int, default=2000)
    parser.add_argument("--days", type=int, default=14)
    parser.add_argument("--customers", type=int, default=1000)
    parser.add_argument("--start", type=date.fromisoformat, default=date(2026, 12, 1))
    parser.add_argument("--replays", type=int, default=150)
    parser.add_argument("--overlay", choices=("day20", "none"), default="day20")
    parser.add_argument("--refunded", choices=("on", "off"), default="on")
    parser.add_argument("--hard-deletes", choices=("off",), default="off")
    args = parser.parse_args()
    generate_dataset(args.out, args.seed, args.orders, args.days, args.customers, args.start,
                     args.replays, args.overlay, args.refunded == "on")


if __name__ == "__main__":
    main()
