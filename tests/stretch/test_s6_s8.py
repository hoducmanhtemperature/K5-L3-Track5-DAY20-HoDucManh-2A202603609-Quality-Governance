import pytest

from lib.io import read_json
from lib.paths import FIXTURES
from stretch.erasure import erasure_plan
from stretch.training_gate import check_training
from stretch.volume import baseline_band, distribution_check, freshness_check, slo_check, volume_check

pytestmark = pytest.mark.stretch


def attempt(label, function, *args, **kwargs):
    try:
        return function(*args, **kwargs)
    except NotImplementedError:
        pytest.skip(f"Stretch {label} chưa làm")


def test_s6_volume():
    assert attempt("S6", volume_check, 1000, 260) == {"volume_ratio": 0.26, "action": "WARN"}, "Thiếu cảnh báo"
    assert attempt("S6", volume_check, 250, 260)["action"] == "PASS", "So với baseline cùng khung giờ"


def signals():
    return read_json(FIXTURES / "s6/signals.json")


def test_s6_freshness():
    case = signals()["freshness"]
    result = attempt("S6", freshness_check, case["checked_at"], case["latest_published_at"])
    assert result == {"age_minutes": 19.0, "action": "WARN"}, "19 phút vượt ngưỡng 15 phút"
    assert freshness_check("2026-12-03T08:20:00+07:00",
                           "2026-12-03T08:05:00+07:00")["action"] == "PASS", "Đúng bằng ngưỡng vẫn PASS"
    assert freshness_check("2026-12-03T01:20:00Z",
                           "2026-12-03T01:01:00Z")["age_minutes"] == 19.0, "Chấp nhận hậu tố Z"
    with pytest.raises(ValueError):
        freshness_check("2026-12-03T08:20:00", "2026-12-03T08:01:00+07:00")
    with pytest.raises(ValueError):
        freshness_check(case["latest_published_at"], case["checked_at"])
    with pytest.raises(ValueError):
        freshness_check(case["checked_at"], case["latest_published_at"], max_minutes=float("nan"))


def test_s6_baseline_band():
    case = signals()["volume"]
    result = attempt("S6", baseline_band, case["history"], case["observed"])
    assert result == {"expected": 981.33, "lower": 861.13, "upper": 1101.53,
                      "z_score": -18.0, "action": "WARN"}, "Dải nền kiểu Elementary, làm tròn 2 chữ số"
    assert baseline_band(case["history"], case["normal"])["action"] == "PASS", "1.000 còn trong dải"
    assert baseline_band(case["history"], case["observed"],
                         direction="spike")["action"] == "PASS", "Hướng spike không báo khi sụt"
    for direction, action in (("spike", "WARN"), ("both", "WARN"), ("drop", "PASS")):
        assert baseline_band(case["history"], 1200, direction=direction)["action"] == action, \
            f"1.200 vượt cận trên: {direction} phải cho {action}"
    phang = baseline_band([1000, 1000], 900)
    assert phang["z_score"] is None and phang["action"] == "WARN", "Độ lệch chuẩn 0 cho z_score None"
    with pytest.raises(ValueError):
        baseline_band([1000], 900)
    with pytest.raises(ValueError):
        baseline_band(case["history"], case["observed"], direction="xuong")
    for bad in (dict(observed=float("nan")), dict(history=[940, float("nan"), 1020]),
                dict(sensitivity=float("nan")), dict(sensitivity=float("inf"))):
        args = {"history": case["history"], "observed": case["observed"]} | bad
        with pytest.raises(ValueError):
            baseline_band(**args)  # NaN làm mọi phép so sai nên sẽ lọt thành PASS


def test_s6_distribution():
    case = signals()["distribution"]
    result = attempt("S6", distribution_check, case["history"], case["observed"])
    assert result == {"share": 0.04, "expected": 0.22, "lower": 0.19, "upper": 0.25,
                      "z_score": -18.0, "action": "WARN"}, "paid 4 % lệch khỏi dải 19–25 %"
    assert distribution_check(case["history"], case["normal"])["action"] == "PASS", "Lô bình thường PASS"
    assert distribution_check(case["history"], {"paid": 40, "pending": 52, "cancelled": 8})["action"] == "WARN", \
        "Tỷ trọng tăng vọt cũng là lệch phân phối"
    with pytest.raises(ValueError):
        distribution_check(case["history"], {"paid": 0, "pending": 0, "cancelled": 0})


def test_s6_slo():
    case = signals()["slo"]
    result = attempt("S6", slo_check, case["good"], case["total"], case["target"])
    assert result == {"sli": 0.995, "budget_remaining": 0.5, "action": "PASS"}, "0,995 ≥ 0,99 nên PASS"
    thieu = slo_check(197, case["total"], case["target"])
    assert thieu["action"] == "WARN" and thieu["budget_remaining"] == -0.5, "Ngân sách lỗi có thể âm"
    assert slo_check(0, 0) == {"sli": None, "budget_remaining": None, "action": "PASS"}, "Tổng 0 chưa có SLI"
    with pytest.raises(ValueError):
        slo_check(case["total"] + 1, case["total"])


def test_s7_training_gate():
    cutoff = "2026-12-03T02:00:00Z"
    row = dict(order_id="O-1", split="train", feature_id="late", prediction_at=cutoff,
               available_at="2026-12-03T02:00:01Z")
    result = attempt("S7", check_training, [row, row | {"split": "test", "feature_id": "ok",
                                                        "available_at": cutoff}])
    assert result == {"decision": "HOLD", "future_features": ["late"], "overlap_orders": ["O-1"]}, (
        "Kiểm thời điểm có feature và việc chia split"
    )


def test_s8_erasure():
    graph = read_json(FIXTURES / "s8/asset_graph.json")
    plan = attempt("S8", erasure_plan, graph["assets"], graph["source"],
                   effective_date=graph["effective_date"])
    got = {row["asset_id"]: row["action"] for row in plan["actions"]}
    assert got == {"customers": "delete", "agent_cache": "delete", "legal_archive": "retain_legal_hold",
                   "export_backup": "escalate"}, "Sai quyết định theo tài sản"
    assert len(plan["audit"]) == len(plan["actions"]), "Mỗi quyết định có một dòng audit"
    assert slo_check(99, 100, 0.99) == {"sli": 0.99, "budget_remaining": 0.0, "action": "PASS"}, \
        "Đúng bằng mục tiêu vẫn PASS, ngân sách vừa hết"
