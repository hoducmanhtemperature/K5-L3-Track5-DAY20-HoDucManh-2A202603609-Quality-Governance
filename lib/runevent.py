# vendored from _shared/lineage/runevent.py v1.0.0 sha256=cecb1c97d5325619f177ec5c18c42f3a825dc38261fd6382ff601367bdd9a1c4
# SHA-256 is computed over the exact UTF-8 bytes following the vendoring header.
from jsonschema import Draft202012Validator, FormatChecker
from referencing import Registry, Resource

from lib.clock import utc
from lib.io import read_json
from lib.paths import SCHEMAS

NAMESPACE = "urn:ai20k:t2:day20"
PRODUCER = "https://github.com/VinUni-AI20k/GD2-Track2-Day20-Quality-Governance-Lab/releases/tag/v1.0.0"
RUN_SCHEMA = "https://openlineage.io/spec/2-0-2/OpenLineage.json"
COLUMN_SCHEMA = "https://openlineage.io/spec/facets/1-2-0/ColumnLineageDatasetFacet.json"
VERSION_SCHEMA = "https://openlineage.io/spec/facets/1-0-0/DatasetVersionDatasetFacet.json"


def dataset(ref, column_facet=None):
    value = {"namespace": ref.namespace, "name": ref.name, "facets": {}}
    if ref.version is not None:
        value["facets"]["version"] = dataset_version_facet(ref.version)
    if column_facet:
        value["facets"]["columnLineage"] = column_facet
    return value


def dataset_version_facet(version):
    return {"_producer": PRODUCER, "_schemaURL": VERSION_SCHEMA, "datasetVersion": version}


def column_lineage_facet(ref, edges):
    fields = {}
    for edge in sorted(set(edges)):
        if (edge.target.namespace, edge.target.name) == (ref.namespace, ref.name):
            field = fields.setdefault(edge.target.field, {"inputFields": []})
            field["inputFields"].append({"namespace": edge.source.namespace,
                                         "name": edge.source.name, "field": edge.source.field})
    return {"_producer": PRODUCER, "_schemaURL": COLUMN_SCHEMA, "fields": fields} if fields else None


def to_wire(context, event_type, inputs, outputs):
    return {
        "eventType": event_type, "eventTime": utc(context.event_time), "producer": PRODUCER,
        "schemaURL": RUN_SCHEMA + "#/$defs/RunEvent",
        "run": {"runId": context.run_id, "facets": {}},
        "job": {"namespace": NAMESPACE, "name": context.job_name, "facets": {}},
        "inputs": inputs, "outputs": outputs,
    }


def validate(event):
    names = ("OpenLineage-2-0-2.json", "OpenLineage-1-0-2.json",
             "ColumnLineageDatasetFacet-1-2-0.json", "DatasetVersionDatasetFacet.json")
    schemas = [read_json(SCHEMAS / name) for name in names]
    registry = Registry().with_resources((spec["$id"], Resource.from_contents(spec)) for spec in schemas)

    def validate_ref(ref, value):
        Draft202012Validator({"$ref": ref}, registry=registry,
                             format_checker=FormatChecker()).validate(value)

    validate_ref(RUN_SCHEMA + "#/$defs/RunEvent", event)
    for ref in event["inputs"] + event["outputs"]:
        for name, schema, definition in (
            ("columnLineage", COLUMN_SCHEMA, "ColumnLineageDatasetFacet"),
            ("version", VERSION_SCHEMA, "DatasetVersionDatasetFacet"),
        ):
            if name in ref.get("facets", {}):
                validate_ref(f"{schema}#/$defs/{definition}", ref["facets"][name])
