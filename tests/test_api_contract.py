from inspect import signature

import lab_api
from lib.io import canonical
from lib.types import Decision, GateResult, ImpactResult, RuleResult


def test_lab_api_signatures():
    signatures = {
        "summarize_rule": "rule eligible_count bad_ids", "decide_action": "results",
        "validate_envelope": "raw", "deduplicate": "events", "reconcile": "con candidate_id cutoff",
        "classify_changes": "base proposed", "required_bump": "changes",
        "contract_gate": "base proposed migration trusted_approvals ownership rows",
        "build_run_event": "context event_type inputs outputs column_edges",
        "trace_impact": "events origin run_ids expected_edges",
        "detect_pii": "value", "find_pii_spans": "text",
        "classify_columns": "samples threshold", "decide": "principal request",
        "read_orders": "con decision",
    }
    assert set(lab_api.__all__) == signatures.keys(), "API công khai thiếu hàm"
    for name, args in signatures.items():
        assert list(signature(getattr(lab_api, name)).parameters) == args.split(), f"Sai chữ ký {name}"


def test_result_types_serializable():
    for result in (Decision(False, "ROLE_DENIED"), GateResult("HOLD", "EMPTY_SILVER"),
                   ImpactResult("0/0", [], {}, {}),
                   RuleResult("Q03", 0, [], None, "NO_DATA", "ERROR", "HOLD")):
        assert canonical(result).startswith("{"), "Kết quả cần tuần tự hóa được sang JSON"
