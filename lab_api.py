"""Stable student function interface for the public and private graders."""
from starter.contract_ci import classify_changes, contract_gate, required_bump
from starter.gates import deduplicate, reconcile, validate_envelope
from starter.governance import classify_columns, decide, detect_pii, find_pii_spans, read_orders
from starter.lineage import build_run_event, trace_impact
from starter.quality import decide_action, summarize_rule

__all__ = [
    "summarize_rule", "decide_action", "validate_envelope", "deduplicate", "reconcile",
    "classify_changes", "required_bump", "contract_gate", "build_run_event", "trace_impact",
    "detect_pii", "find_pii_spans", "classify_columns", "decide", "read_orders",
]
