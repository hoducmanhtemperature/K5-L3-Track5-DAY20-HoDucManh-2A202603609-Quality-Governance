from lib.io import write_json, write_jsonl, write_text

REQUIRED_OUTPUTS = (
    "preflight.json", "baseline.json", "quality.json", "gate.json", "integration.json", "quarantine.jsonl",
    "ci/results.xml", "ci/summary.json", "pii.json", "audit.jsonl", "access.json", "score_public.json",
    "lineage/deck/events.jsonl", "lineage/deck/impact.json", "lineage/deck/graph.mmd",
    "lineage/full/events.jsonl", "lineage/full/impact.json", "lineage/full/graph.mmd",
)


def write_lineage(out, events, impacts, silver):
    write_jsonl(out / "events.jsonl", events)
    write_jsonl(out / "silver.jsonl", silver)
    source, bronze = impacts
    fields = source.impacts | {"orders_agent": source.impacts.get("serving.orders_agent/order_status")}
    write_json(out / "impact.json", {
        "coverage": source.coverage, "from_source": fields, "from_bronze": bronze.impacts,
        "paths": source.paths, "observed_edges": source.observed_edges,
    })
    nodes, links = {}, []
    for edge in source.observed_edges:
        for node in (edge.source, edge.target):
            nodes.setdefault(node, f"n{len(nodes) + 1}")
        links.append(f"  {nodes[edge.source]} --> {nodes[edge.target]}")
    labels = [f'  {label}["{node.name}/{node.field}"]' for node, label in nodes.items()]
    write_text(out / "graph.mmd", "\n".join(["flowchart LR", *labels, *links]) + "\n")
