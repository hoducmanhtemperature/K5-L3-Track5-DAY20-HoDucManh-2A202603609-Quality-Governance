"""Hằng số và hàm kiểm facet OpenLineage dùng chung cho S11–S12. Lab cung cấp sẵn, không phải TODO."""
from jsonschema import Draft202012Validator, FormatChecker
from referencing import Registry, Resource

from lib.io import read_json
from lib.paths import SCHEMAS
from lib.runevent import NAMESPACE, PRODUCER, RUN_SCHEMA, validate

PARENT_SCHEMA = "https://openlineage.io/spec/facets/1-2-0/ParentRunFacet.json"
JOB_TYPE_SCHEMA = "https://openlineage.io/spec/facets/2-0-4/JobTypeJobFacet.json"
# Facet tự định nghĩa phải có _schemaURL riêng; lab dùng URL tài liệu trong repo.
MLFLOW_SCHEMA = "https://github.com/VinUni-AI20k/K5-L3L4-Track2-Day20-Quality-Governance-Student/blob/main/docs/STRETCH.md#s12--mlflow"

__all__ = ["NAMESPACE", "PRODUCER", "PARENT_SCHEMA", "JOB_TYPE_SCHEMA", "MLFLOW_SCHEMA", "validate_full"]


def _registry():
    names = ("OpenLineage-2-0-2.json", "ParentRunFacet-1-2-0.json", "JobTypeJobFacet-2-0-4.json")
    specs = [read_json(SCHEMAS / name) for name in names]
    return Registry().with_resources((spec["$id"], Resource.from_contents(spec)) for spec in specs)


def validate_full(event: dict) -> None:
    """Kiểm RunEvent 2-0-2 rồi kiểm thêm facet parent (1-2-0) và jobType (2-0-4) nếu có."""
    validate(event)
    registry = _registry()
    checks = (
        (event["run"]["facets"].get("parent"), f"{PARENT_SCHEMA}#/$defs/ParentRunFacet"),
        (event["job"]["facets"].get("jobType"), f"{JOB_TYPE_SCHEMA}#/$defs/JobTypeJobFacet"),
    )
    for value, ref in checks:
        if value is not None:
            Draft202012Validator({"$ref": ref}, registry=registry,
                                 format_checker=FormatChecker()).validate(value)
    assert event["schemaURL"].startswith(RUN_SCHEMA)
