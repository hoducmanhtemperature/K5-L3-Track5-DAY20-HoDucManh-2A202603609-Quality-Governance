import pytest

from lab_api import decide_action, summarize_rule
from lib.harness import measure_quality
from lib.io import read_yaml
from lib.paths import CONTRACTS
from lib.types import RuleSpec

EXPECTED = {
    "Q01": (3, ["q01-unmatched", "q01-wrong"]),
    "Q02": (3, ["q02-cutoff", "q02-drift"]),
    "Q03": (3, ["q03-blank", "q03-null"]),
    "Q04": (4, ["q04-negative", "q04-status", "q04-string"]),
    "Q05": (2, ["O-1042/42"]),
    "Q06": (20, ["q06-late"]),
}


def rules():
    return [RuleSpec(**item) for item in read_yaml(CONTRACTS / "quality_rules.yaml")]


def test_clean_all_pass():
    results = measure_quality("clean")
    assert len(results) == 6 and all(r.action == "PASS" and r.pass_rate == 1 for r in results), (
        "Sáu rule trên fixture sạch đều phải đạt"
    )


@pytest.mark.parametrize("identifier", EXPECTED, ids=list(EXPECTED))
def test_diagnostic_bad_ids_and_denominators(identifier):
    result = {r.rule_id: r for r in measure_quality()}[identifier]
    eligible, bad = EXPECTED[identifier]
    assert result.eligible_count == eligible and result.bad_ids == bad, (
        f"Kiểm phạm vi và tập ID của {identifier}"
    )
    assert result.pass_rate == (eligible - len(bad)) / eligible, "Sai tỷ lệ đạt"


def test_q01_unmatched_reference_is_violation():
    assert "q01-unmatched" in measure_quality()[0].bad_ids, "Thiếu ledger phải được tính là vi phạm"


def test_q04_string_amount_is_type_error():
    result = measure_quality()[3]
    assert "q04-string" in result.bad_ids and "q04-refunded" not in result.bad_ids, (
        "Giữ kiểu nguồn và chấp nhận refunded"
    )


def test_q06_boundary_300s_passes_301s_fails():
    assert measure_quality()[5].bad_ids == ["q06-late"], "300 giây đạt và 301 giây lỗi"


def test_q06_rate_19_of_20_pass_18_of_20_warn():
    rule = rules()[-1]
    assert summarize_rule(rule, 20, ["late"]).action == "PASS", "19/20 đạt ngưỡng"
    assert summarize_rule(rule, 20, ["late", "skew"]).action == "WARN", "18/20 cần cảnh báo"


def test_no_data_actions_by_severity():
    for rule in rules():
        result = summarize_rule(rule, 0, [])
        assert result.pass_rate is None and result.outcome == "NO_DATA", "Mẫu số 0 cần NO_DATA"
        assert result.action == ("WARN" if rule.severity == "WARN" else "HOLD"), "Sai action NO_DATA"


def test_batch_action_most_severe():
    error, _, quarantine, _, warning, _ = rules()
    results = [summarize_rule(rule, 1, ["bad"]) for rule in (warning, quarantine, error)]
    assert decide_action([]) == "PASS", "Lô không có kết quả khởi tạo ở PASS"
    assert [decide_action(results[:i]) for i in (1, 2, 3)] == ["WARN", "QUARANTINE", "HOLD"], (
        "Chọn hành động nặng nhất"
    )
