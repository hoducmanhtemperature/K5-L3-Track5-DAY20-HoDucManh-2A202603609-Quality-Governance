import pytest

from lib.io import read_json
from lib.paths import FIXTURES
from stretch.escalation import escalation_decision, validate_raci
from stretch.unit_drift import classify_unit_change, unit_drift_check

pytestmark = pytest.mark.stretch


def attempt(label, function, *args, **kwargs):
    try:
        return function(*args, **kwargs)
    except NotImplementedError:
        pytest.skip(f"Stretch {label} chưa làm")


def test_s9_contract_unit_change():
    data = read_json(FIXTURES / "s9/contracts.json")
    got = attempt("S9", classify_unit_change, data["base"], data["candidate"])
    assert got == [{"column": "ship_distance", "from": "km", "to": "m", "change": "major"}], (
        "Đổi đơn vị mà giữ kiểu vẫn là thay đổi major"
    )
    assert attempt("S9", classify_unit_change, data["base"], data["base"]) == [], "Không đổi thì rỗng"


def test_s9_runtime_drift():
    data = read_json(FIXTURES / "s9/contracts.json")
    got = attempt("S9", unit_drift_check, data["baseline_values"], data["observed_values"])
    assert got == {"median_ratio": 1000.0, "action": "BLOCK"}, "Trung vị lệch ×1000 phải chặn batch"
    same = attempt("S9", unit_drift_check, data["baseline_values"], data["baseline_values"])
    assert same == {"median_ratio": 1.0, "action": "PASS"}
    assert attempt("S9", unit_drift_check, [], [1.0]) == {"median_ratio": None, "action": "NO_DATA"}


def test_s10_raci():
    data = read_json(FIXTURES / "s10/charter.json")
    assert attempt("S10", validate_raci, data["change_raci"]) == {"valid": True, "accountable": "orders_owner"}
    bad = attempt("S10", validate_raci, data["bad_raci"])
    assert bad["valid"] is False and bad["accountable"] is None, "Mỗi thay đổi có đúng một A"


def test_s10_escalation():
    data = read_json(FIXTURES / "s10/charter.json")
    got = attempt("S10", escalation_decision, data["incident"], data)
    assert got == {
        "incident_id": "INC-20",
        "decider": "orders_owner",
        "exception_approver": "data_council",
        "respond_by": "2026-12-04T07:40:00Z",
        "notify": ["cancel_training_set"],
        "consulted": ["privacy_officer"],
        "evidence": ["results/gate.json", "results/ci/summary.json", "results/lineage/full/events.jsonl"],
    }, "Sai người quyết định, hạn phản hồi hoặc danh sách thông báo"
