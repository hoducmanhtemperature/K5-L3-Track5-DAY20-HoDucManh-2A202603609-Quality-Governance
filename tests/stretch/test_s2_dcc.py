import pytest

from lib.io import read_json
from stretch.dcc_parity import run

pytestmark = [pytest.mark.stretch, pytest.mark.live]


def test_three_cases(tmp_path):
    # Cần uv và mạng cho lần tải datacontract-cli đầu tiên.
    try:
        run(tmp_path)
    except NotImplementedError:
        pytest.skip("Stretch S2 chưa làm")
    cases = read_json(tmp_path / "dcc_parity.json")["cases"]
    assert [row["case"] for row in cases] == ["minor_rename", "major_unapproved", "major_approved"], "Thiếu ca"
    assert [row["core"] for row in cases] == ["BLOCK", "BLOCK", "PASS"], "Kết luận core phải khớp CP3"
    assert all({"breaking_exit", "ci_exit"} <= row.keys() for row in cases), "Cần ghi mã thoát của CLI"
