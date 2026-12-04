import pytest

from lib.io import read_jsonl
from stretch.draft_contract import run

pytestmark = pytest.mark.stretch


def test_mock_draft_four_issues(tmp_path):
    try:
        issues = run(tmp_path)
    except NotImplementedError:
        pytest.skip("Stretch S5 chưa làm")
    assert set(issues) == {"PHONE_CLASSIFICATION", "AMOUNT_REQUIRED", "STATUS_ENUM", "PRIMARY_KEY"}, (
        "Cần tìm đủ bốn lỗi của bản nháp mock"
    )
    usage = read_jsonl(tmp_path / "llm_usage.jsonl")
    assert len(usage) == 1 and usage[0]["mode"] == "mock" and float(usage[0]["cost_usd"]) == 0, (
        "Mock cần một lượt ghi log với chi phí bằng 0"
    )
