import os

import pytest

from lib.paths import RESULTS
from stretch.replay_lineage import replay

pytestmark = [pytest.mark.stretch, pytest.mark.docker]


def test_replay_full_case(tmp_path):
    # Cần Marquez đang chạy (python run.py up) và kết quả của python run.py all.
    events = RESULTS / "lineage/full/events.jsonl"
    if not events.is_file():
        pytest.skip("Chạy python run.py all trước")
    # Trong container của lab, compose đặt LAB_MARQUEZ_URL=http://api:5000; chạy trên máy thì dùng cổng đã publish.
    base = os.environ.get("LAB_MARQUEZ_URL") or f"http://127.0.0.1:{int(os.environ.get('LAB_PORT_BASE', 29200)) + 1}"
    try:
        codes = replay(events, f"{base.rstrip('/')}/api/v1/lineage", tmp_path / "marquez_jobs.json")
    except NotImplementedError:
        pytest.skip("Stretch S4 chưa làm")
    assert len(codes) == 8 and all(code in (200, 201) for code in codes), "Cần 8 mã HTTP 200 hoặc 201"
