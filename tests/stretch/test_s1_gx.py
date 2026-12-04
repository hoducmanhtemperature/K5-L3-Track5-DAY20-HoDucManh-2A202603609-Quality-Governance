import pytest

from lib.fixtures import cp2
from stretch.gx_suite import check

pytestmark = pytest.mark.stretch


def test_checkpoint_parity():
    pytest.importorskip("great_expectations", reason="Cần cài extra gx")
    raw, _ = cp2("replay")
    row = raw[0]["after"] | {"source_seq": 42}
    try:
        check([row])
    except NotImplementedError:
        pytest.skip("Stretch S1 chưa làm")
    assert check([row]), "GX cần chấp nhận hàng đầy đủ và đúng miền"
    assert not check([row, row]), "GX cần phát hiện khóa ghép bị trùng"
    assert not check([row | {"customer_id": " ", "amount_vnd": -1, "status": "shipped?"}]), (
        "GX cần phát hiện lỗi Q03 và Q04"
    )
