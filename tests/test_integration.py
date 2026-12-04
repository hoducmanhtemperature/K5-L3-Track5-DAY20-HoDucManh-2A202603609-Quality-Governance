from lib.harness import integration
from lib.io import read_json
from lib.paths import DATA


def test_integration_counts_match_expected(tmp_path):
    actual = integration(DATA / "integration", tmp_path)["counts"]
    assert actual == read_json(DATA / "expected/public.json")["integration"], (
        "Số liệu tích hợp phải tái lập từ dữ liệu seed 20"
    )


def test_naive_candidate_held_silver_candidate_published(tmp_path):
    result = integration(DATA / "integration", tmp_path)
    assert result["hold"]["decision"] == "HOLD" and result["hold"]["pointer_after"] == "gold-prev", (
        "Gold ngây thơ phải bị giữ"
    )
    assert result["good"]["decision"] == "PUBLISH" and result["good"]["pointer_changed"], (
        "Lô phục hồi cần công bố đúng một lần"
    )
