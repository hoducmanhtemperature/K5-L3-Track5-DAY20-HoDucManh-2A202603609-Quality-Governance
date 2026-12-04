from jsonschema import Draft202012Validator

from lib.io import read_json
from lib.paths import SCHEMAS

TABLE_MAP = {"bronze.order_receipts": "bronze.order_events",
             "silver.orders": "bronze.order_events"}


def dataset_version(manifest: dict, table: str, prefer: str = "delta") -> str | None:
    bridge = Draft202012Validator(read_json(SCHEMAS / "day19-run-manifest.schema.json"))
    upstream = Draft202012Validator(read_json(SCHEMAS / "day19-upstream-manifest.schema.json"))
    if not bridge.is_valid(manifest):
        upstream.validate(manifest)
    sources = {}
    for entry in manifest["inputs"]:
        if TABLE_MAP.get(entry["table"], entry["table"]) == table:
            if "delta_version" in entry:
                sources["delta"] = "delta:" + entry["delta_version"]
            if "snapshot_id" in entry:
                sources["iceberg"] = "iceberg:" + entry["snapshot_id"]
    return sources.get(prefer) or sources.get("delta") or sources.get("iceberg")
