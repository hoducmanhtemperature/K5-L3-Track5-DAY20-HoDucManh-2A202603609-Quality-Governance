from copy import deepcopy
from dataclasses import replace
import subprocess
import sys

from lab_api import deduplicate, validate_envelope
from lib.fixtures import cp2, to_event
from lib.harness import fixture_gate
from lib.paths import ROOT


def test_envelope_error_codes(tmp_path):
    raw, _ = cp2("replay")
    assert validate_envelope(raw[0]) is None, "Envelope mẫu cần qua Bronze"
    for path, value, code in [
        (("op",), "d", "BAD_OP"), (("after",), None, "MISSING_AFTER"),
        (("source",), None, "MISSING_SOURCE"), (("source", "source_seq"), True, "BAD_SOURCE_SEQ"),
        (("after", "order_id"), " ", "EMPTY_ORDER_ID"), (("ingest_ts",), "yesterday", "BAD_TIMESTAMP"),
    ]:
        variant = deepcopy(raw[0])
        target = variant if len(path) == 1 else variant[path[0]]
        target[path[-1]] = value
        assert validate_envelope(variant) == code, f"Bronze cần trả mã {code}"


def test_envelope_edge_values():
    raw, _ = cp2("replay")
    assert validate_envelope(raw[0]) is None, "Envelope mẫu cần qua Bronze"
    assert validate_envelope([]) == "BAD_OP", "Giá trị không phải object cho BAD_OP"
    for path, value, code in [
        (("source", "source_seq"), -1, "BAD_SOURCE_SEQ"),
        (("after", "event_at"), "2026-12-03 01:50:00", "BAD_TIMESTAMP"),
        (("ingest_id",), " ", "BAD_INGEST_ID"),
    ]:
        variant = deepcopy(raw[0])
        target = variant if len(path) == 1 else variant[path[0]]
        target[path[-1]] = value
        assert validate_envelope(variant) == code, f"Bronze cần trả mã {code}"


def test_bronze_quarantine_reference(tmp_path):
    quarantined = fixture_gate("conflict", tmp_path)["quarantine"][0]
    assert quarantined == {
        "rule_id": "BRONZE_ENVELOPE", "run_id": quarantined["run_id"], "batch_id": "conflict",
        "ingest_id": "i-001", "code": "MISSING_SOURCE", "raw_ref": "order_events.jsonl#L1",
    } and quarantined["run_id"], "Cần đủ tham chiếu quarantine ở Bronze"


def test_replay_keeps_one_row(tmp_path):
    result = fixture_gate("replay", tmp_path)
    assert (result["silver_rows"], result["silver_O1042_vnd"], result["replay"]) == (
        1, 240000, ["i-003"]), "Replay không được nhân đôi O-1042"


def test_conflict_quarantines_whole_group(tmp_path):
    result = fixture_gate("conflict", tmp_path)
    assert [q["ingest_id"] for q in result["quarantine"]] == ["i-001", "i-002", "i-003"], (
        "Cách ly toàn bộ nhóm xung đột và envelope hỏng"
    )
    assert result["decision"] == "HOLD" and result["good"]["pointer_after"] == "gold-prev", (
        "Xung đột phải giữ con trỏ hiện tại"
    )


def test_conflict_checked_before_row_rules():
    raw, _ = cp2("replay")
    raw[1]["after"]["amount_vnd"] = "240000"
    result = deduplicate([to_event(row) for row in raw])
    assert result.quarantined_ids == ["i-002", "i-003"] and not result.kept, (
        "Cần so payload nguồn trước khi bỏ hàng sai kiểu"
    )


def test_hold_keeps_previous_pointer(tmp_path):
    result = fixture_gate("hold", tmp_path)
    hold = result["hold"]
    assert (hold["decision"], hold["rows"], hold["amount_vnd"], hold["pointer_after"]) == (
        "HOLD", 3, 700000, "gold-prev"), "Gold sai cần giữ gold-prev"
    assert hold["order_diffs"] == [{"order_id": "O-1042", "silver_vnd": 240000,
                                   "candidate_vnd": 480000}], "Cần nêu chênh lệch O-1042"


def test_good_candidate_publishes(tmp_path):
    good = fixture_gate("good", tmp_path)["good"]
    assert (good["decision"], good["rows"], good["amount_vnd"], good["pointer_after"]) == (
        "PUBLISH", 2, 460000, "gold-c0200"), "Công bố Gold đúng cutoff và tổng"


def test_rerun_idempotent(tmp_path):
    result = fixture_gate("fixture", tmp_path)
    assert result["rerun_pointer_changes"] is False, "Chạy lại cùng snapshot không chuyển con trỏ"


def test_exit_codes(tmp_path):
    for case, expected in [("hold", 2), ("fixture", 0)]:
        result = subprocess.run([sys.executable, "run.py", "run", "--case", case,
                                 "--out", str(tmp_path / case)], cwd=ROOT, capture_output=True)
        assert result.returncode == expected, (
            f"Mã thoát ca {case} phải là {expected}. {result.stderr.decode().strip()}"
        )


def test_payload_covers_business_fields_only():
    raw, _ = cp2("replay")
    event = to_event(raw[0])
    for field, value in [("customer_id", "C-9999"), ("status", "refunded"), ("amount_vnd", 1),
                         ("currency", "USD"), ("delivery_note", "Giao giờ hành chính")]:
        assert replace(event, **{field: value}).payload != event.payload, (
            f"Đổi {field} là đổi dữ liệu nghiệp vụ"
        )
    assert replace(event, ingest_id="i-999").payload == event.payload, (
        "ingest_id chỉ là metadata lần nhận"
    )


def test_delivery_note_conflict_quarantines_whole_group():
    raw, _ = cp2("replay")
    raw[0]["after"]["delivery_note"] = "Ghi chú ban đầu"
    raw[1]["after"]["delivery_note"] = "Ghi chú đã thay đổi"
    result = deduplicate([to_event(row) for row in raw])
    assert not result.kept and result.quarantined_ids == ["i-002", "i-003"], (
        "Cùng khóa nguồn nhưng khác delivery_note là xung đột, không phải replay"
    )
