import argparse
from dataclasses import dataclass
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from xml.etree import ElementTree

from lib.hashing import manifest_errors
from lib.io import read_json, read_jsonl, write_json
from lib.paths import ROOT
from lib.results import REQUIRED_OUTPUTS
from run import secret_violations


@dataclass(frozen=True)
class Criterion:
    id: str
    points: float
    file: str
    tests: tuple[str, ...]
    evidence: str


def criterion(identifier, points, test_file, tests, evidence):
    return Criterion(identifier, points, f"tests/test_{test_file}.py",
                     tuple(tests.split()), f"results/{evidence}")


CRITERIA = tuple(
    criterion(f"R1.q0{i}", 2, "cp1_quality", f"test_diagnostic_bad_ids_and_denominators[Q0{i}]"
              + (" test_q06_rate_19_of_20_pass_18_of_20_warn" if i == 6 else ""), "quality.json")
    for i in range(1, 7)
) + (
    criterion("R1.actions", 2, "cp1_quality", "test_no_data_actions_by_severity test_batch_action_most_severe",
              "quality.json"),
    criterion("R2.bronze", 4, "cp2_gates", "test_envelope_error_codes test_envelope_edge_values "
              "test_bronze_quarantine_reference", "gate.json"),
    criterion("R2.replay", 3, "cp2_gates", "test_replay_keeps_one_row", "gate.json"),
    criterion("R2.conflict", 4, "cp2_gates", "test_conflict_quarantines_whole_group "
              "test_conflict_checked_before_row_rules "
              "test_delivery_note_conflict_quarantines_whole_group", "gate.json"),
    criterion("R2.groups", 4, "cp2_gates", "test_hold_keeps_previous_pointer", "gate.json"),
    criterion("R2.pointer", 2, "cp2_gates", "test_hold_keeps_previous_pointer test_exit_codes", "gate.json"),
    criterion("R2.publish", 1, "cp2_gates", "test_good_candidate_publishes test_rerun_idempotent", "gate.json"),
    criterion("R2.integration", 2, "integration", "test_integration_counts_match_expected "
              "test_naive_candidate_held_silver_candidate_published", "integration.json"),
    criterion("R3.classify", 7, "cp3_contract_ci", "test_classify_rename_is_two_breaking_changes "
              "test_compatible_changes test_required_to_optional_is_compatible " + " ".join(
                  f"test_breaking_rows[{name}]" for name in (
                      "drop", "add_required", "optional_to_required", "narrow_type", "other_type",
                      "narrow_enum", "primary_key")), "ci/summary.json"),
    criterion("R3.minor", 2, "cp3_contract_ci", "test_minor_rename_blocked", "ci/summary.json"),
    criterion("R3.approvals", 2, "cp3_contract_ci", "test_major_unapproved_blocked", "ci/summary.json"),
    criterion("R3.fixture", 2, "cp3_contract_ci", "test_major_approved_passes_with_fixture "
              "test_fixture_skipped_when_blocked_early", "ci/summary.json"),
    criterion("R3.junit", 3, "cp3_contract_ci", "test_junit_three_cases_two_failures", "ci/results.xml"),
    criterion("R3.workflow", 2, "cp3_contract_ci", "test_workflow_reads_registry_from_base", "ci/results.xml"),
    criterion("R4.events", 3, "cp4_lineage", "test_events_valid_against_schema "
              "test_start_then_single_terminal_event", "lineage/full/events.jsonl"),
    criterion("R4.run_id", 1, "cp4_lineage", "test_ol_run_id_matches_normalize_run", "lineage/deck/silver.jsonl"),
    criterion("R4.version", 1, "cp4_lineage", "test_normalize_input_carries_day19_version",
              "lineage/deck/events.jsonl"),
    criterion("R4.hold", 1, "cp4_lineage", "test_hold_emits_fail_without_gold_output", "lineage/hold/events.jsonl"),
    criterion("R4.paths", 3, "cp4_lineage", "test_deck_case_coverage_2_of_3_possible_impact "
              "test_full_case_coverage_3_of_3_confirmed", "lineage/deck/impact.json"),
    criterion("R4.coverage", 2, "cp4_lineage", "test_duplicate_edges_counted_once", "lineage/full/impact.json"),
    criterion("R4.levels", 2, "cp4_lineage", "test_deck_case_coverage_2_of_3_possible_impact "
              "test_full_case_coverage_3_of_3_confirmed", "lineage/full/impact.json"),
    criterion("R5.values", 2, "cp5_governance", "test_detect_pii_16_values", "pii.json"),
    criterion("R5.spans", 3, "cp5_governance", "test_spans_precision_recall_public_partial "
              "test_spans_precision_recall_public", "pii.json"),
    criterion("R5.labels", 1, "cp5_governance", "test_customers_contract_labels", "pii.json"),
    criterion("R5.pdp", 4, "cp5_governance", "test_decide_matrix_8_requests "
              "test_region_from_principal_not_request", "audit.jsonl"),
    criterion("R5.region", 2, "cp5_governance", "test_allow_rows_masked_and_region_filtered", "access.json"),
    criterion("R5.mask", 2, "cp5_governance", "test_no_raw_pii_in_outputs", "access.json"),
    criterion("R5.pep", 1, "cp5_governance", "test_deny_makes_no_sql_call", "audit.jsonl"),
    criterion("R5.audit", 2, "cp5_governance", "test_one_audit_line_per_request_with_reason", "audit.jsonl"),
    Criterion("R6.reproduce", 3, "", (), "results/integration.json"),
)
assert sum(rule.points for rule in CRITERIA) == 85


def environment():
    env = dict(os.environ)
    for key in ("OPENROUTER_API_KEY", "LLM_API_KEY", "PYTEST_ADDOPTS", "PYTHONPATH"):
        env.pop(key, None)
    return env | {"LLM_MODE": "mock", "LAB_DENY_NETWORK": "1", "PYTEST_DISABLE_PLUGIN_AUTOLOAD": "1",
                  "PYTHONUTF8": "1"}


def commit_at(root):
    try:
        result = subprocess.run(["git", "rev-parse", "--verify", "HEAD"], cwd=root,
                                text=True, capture_output=True)
    except FileNotFoundError:
        return "0" * 40
    value = result.stdout.strip()
    return value if len(value) == 40 else "0" * 40


def run_pytest(root, work, nodes, timeout):
    xml = work / "pytest.xml"
    args = [sys.executable, "-m", "pytest", "-p", "pytest_timeout", f"--timeout={timeout}",
            "-q", "-o", "cache_dir=" + str(work / "cache"), "--junitxml", str(xml),
            "--basetemp", str(work / "tmp"), *nodes]
    try:
        completed = subprocess.run(args, cwd=root, env=environment(), capture_output=True,
                                   text=True, timeout=timeout * len(nodes) + 5)
    except subprocess.TimeoutExpired:
        return dict.fromkeys(nodes, "error")
    if completed.returncode not in (0, 1) or not xml.exists():
        return dict.fromkeys(nodes, "error")
    results = {}
    for node in ElementTree.parse(xml).iter("testcase"):
        name = node.get("name")
        failure = node.find("failure")
        status = "pass"
        if node.find("error") is not None:
            status = "error"
        elif node.find("skipped") is not None:
            status = "skip"
        elif failure is not None:
            message = failure.get("message", "")
            status = "fail" if ("AssertionError" in message or "NotImplementedError" in message
                                or "assert " in message) else "error"
        results[name] = status
    return {node: results.get(node.split("::")[-1], "error") for node in nodes}


def reproduce(root, work):
    try:
        command = (
            "from pathlib import Path; from lib.harness import everything; from lib.paths import DATA; "
            "from lib.results import REQUIRED_OUTPUTS; import sys; dest = Path(sys.argv[1]); "
            "ok = everything(dest / 'results', dest / 'db', DATA / 'integration'); "
            "sys.exit(0 if ok and all((dest / 'results' / item).is_file() "
            "for item in REQUIRED_OUTPUTS if item not in {'preflight.json', 'score_public.json'}) else 2)"
        )
        proc = subprocess.run([sys.executable, "-c", command, str(work)], cwd=root,
                              timeout=60, env=environment(), text=True, capture_output=True)
    except subprocess.TimeoutExpired:
        return "error"
    if "NotImplementedError" in proc.stderr:
        return "fail"
    return {0: "pass", 2: "fail"}.get(proc.returncode, "error")


def points_record(rule, observed, scores=None):
    passed = observed.count("pass")
    count = len(observed)
    status = ("error" if "error" in observed else "pass" if passed == count
              else "skip" if all(value == "skip" for value in observed) else "fail")
    reasons = {"pass": "Các phép kiểm đạt", "fail": "Có phép kiểm chưa đạt",
               "skip": "Thiếu điều kiện chạy phép kiểm", "error": "Lỗi khi thực thi phép kiểm"}
    fraction = passed / count if scores is None else scores
    return {"id": rule.id, "rubric_row": rule.id.split(".")[0], "status": status,
            "points": round(rule.points * fraction, 3), "max_points": rule.points,
            "measured": {"pass": passed, "fail": observed.count("fail"),
                         "error": observed.count("error"), "skip": observed.count("skip")},
            "expected": {"pass": count}, "reason": reasons[status], "evidence": rule.evidence}


def assess(root, *, hidden_file=None, hidden_map=None, violations=None, reported_commit=None,
           submitted_results=None):
    checks = []
    violations = list(violations or [])
    frozen = manifest_errors(root, ROOT / "FROZEN.sha256", base=True)
    violations.extend(frozen)
    violations.extend(secret_violations(root))
    work = root / ".work/grade"
    work.mkdir(parents=True, exist_ok=True)
    hidden_nodes = {name: f"{hidden_file}::test_hidden[{name}]" for name in
                    sorted(set().union(*(hidden_map or {}).values()))} if hidden_file else {}
    hidden_results = {}
    exposed = False
    with TemporaryDirectory(dir=work, prefix="score-") as directory:
        scratch = Path(directory)
        public_nodes = {rule.id: [f"{rule.file}::{name}" for name in rule.tests]
                        for rule in CRITERIA if rule.tests}
        public_results = {}
        # Pytest isolates tmp_path and applies the deadline to each selected test.
        for row in ("R1", "R2", "R3", "R4", "R5"):
            slot = scratch / row
            slot.mkdir()
            nodes = sorted({node for key, entries in public_nodes.items() if key.startswith(row + ".")
                            for node in entries})
            public_results.update(run_pytest(root, slot, nodes, 60))
        if hidden_nodes:
            slot = scratch / "hidden"
            slot.mkdir()
            outcomes = run_pytest(root, slot, list(hidden_nodes.values()), 30)
            hidden_results = {key: outcomes[node] for key, node in hidden_nodes.items()}
        for rule in CRITERIA:
            if rule.tests:
                statuses = [public_results[node] for node in public_nodes[rule.id]]
            else:
                slot = scratch / rule.id
                slot.mkdir()
                statuses = ["fail" if frozen else reproduce(root, slot)]
                fresh = slot / "results"
                if fresh.is_dir():
                    fresh_violations, exposed = inspect_access(root, fresh)
                    violations.extend(fresh_violations)
                    if submitted_results is not None:
                        differences = compare_evidence(submitted_results, fresh)
                        violations.extend(differences)
                        if differences:
                            statuses = ["fail"]
            statuses.extend(hidden_results[name] for name in sorted((hidden_map or {}).get(rule.id, ())))
            checks.append(points_record(rule, statuses))
    if exposed:
        cap_row(checks, "R5", 5)
    result = {
        "lab": "t2d20", "version": "1.0.0", "commit": reported_commit or commit_at(root),
        "mode": "hidden" if hidden_file else "public", "llm_mode": "mock", "checks": checks,
        "rule_violations": sorted(set(violations)),
        "d_points": round(sum(item["points"] for item in checks), 3), "d_max": 85,
    }
    if hidden_file:
        result["hidden"] = {"passed": list(hidden_results.values()).count("pass"),
                            "total": len(hidden_results), "cases": hidden_results}
    return result


def inspect_access(root, fresh):
    access_file, audit_file = fresh / "access.json", fresh / "audit.jsonl"
    if not access_file.is_file() or not audit_file.is_file():
        return [], False
    from lib.io import canonical

    data, audit = read_json(access_file), read_jsonl(audit_file)
    requests = read_jsonl(root / "tests/fixtures/cp5/access_requests.jsonl")
    customers = read_json(root / "tests/fixtures/cp5/customers.json")
    lines = {row["request_id"]: row for row in audit}
    raw_read = any(row["resource"] in {"silver.orders", "customers"} and
                   lines.get(row["request_id"], {}).get("decision") == "ALLOW" for row in requests)
    events = read_jsonl(fresh / "lineage/full/events.jsonl")
    stream = canonical([data["rows"], audit, events])
    raw_pii = any(row[field] in stream for row in customers for field in ("email", "phone", "national_id"))
    no_audit = any(values and not lines.get(identifier, {}).get("reason")
                   for identifier, values in data["rows"].items())
    messages = []
    if raw_read:
        messages.append("Agent được cấp quyền đọc bảng gốc")
    if raw_pii:
        messages.append("Output, lineage hoặc audit chứa PII đầy đủ")
    if no_audit:
        messages.append("Quyết định cho phép thiếu audit có mã lý do")
    return messages, raw_read or raw_pii


def compare_evidence(submitted, fresh):
    mismatches = []
    for name in REQUIRED_OUTPUTS:
        original, regenerated = submitted / name, fresh / name
        if original.is_file() and regenerated.is_file() and original.read_bytes() != regenerated.read_bytes():
            mismatches.append(f"Bằng chứng nộp không tái lập được ({name})")
    return mismatches


def cap_row(checks, key, limit):
    selected = [check for check in checks if check["rubric_row"] == key]
    total = sum(check["points"] for check in selected)
    if total > limit:
        for check in selected:
            check["points"] = round(check["points"] * limit / total, 3)


def exit_code(result):
    return int(any(item["status"] == "error" for item in result["checks"]))


def main():
    parser = argparse.ArgumentParser(description="Chấm lại bài t2d20 bằng phép kiểm công khai")
    parser.add_argument("--submission", type=Path, default=ROOT)
    parser.add_argument("--out", type=Path)
    parser.add_argument("--profile", choices=("core", "full"), default="core")
    args = parser.parse_args()
    root = args.submission.resolve()
    if not (root / "lab_api.py").is_file() or not (3, 11) <= sys.version_info[:2] < (3, 14):
        print("Cần thư mục bài nộp và Python 3.11, 3.12 hoặc 3.13.", file=sys.stderr)
        return 2
    try:
        result = assess(root)
    except OSError as error:
        print(f"Không tạo được workspace để chấm. {type(error).__name__}: {error}", file=sys.stderr)
        return 2
    write_json(args.out or root / "results/score_public.json", result)
    for item in result["checks"]:
        print(f"{item['id']:<16} {item['status']:<5} {item['points']:g}/{item['max_points']:g}  {item['reason']}")
    for violation in result["rule_violations"]:
        print(f"VI PHẠM: {violation}")
    print(f"Điểm D {result['d_points']:g}/{result['d_max']}")
    return exit_code(result)


if __name__ == "__main__":
    import os as _os, subprocess as _subprocess, sys as _sys

    # Windows defaults to a legacy code page; restart in UTF-8 mode so Vietnamese text prints and loads.
    if _sys.platform == "win32" and not _sys.flags.utf8_mode:
        _os.environ["PYTHONUTF8"] = "1"
        raise SystemExit(_subprocess.call([_sys.executable, "-X", "utf8", *_sys.argv]))

if __name__ == "__main__":
    raise SystemExit(main())
