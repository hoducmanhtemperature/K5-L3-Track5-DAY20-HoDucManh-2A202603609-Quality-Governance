def validate_raci(change_raci: dict) -> dict:
    """Nhận {vai_trò: "A"|"R"|"C"|"I"}. Trả {"valid": bool, "accountable": tên vai trò A hoặc None}.
    Hợp lệ khi có đúng một A và ít nhất một R.
    """
    raise NotImplementedError("TODO S10: validate_raci")


def escalation_decision(incident: dict, charter: dict) -> dict:
    """Áp charter cho một sự cố. Trả dict gồm:
    incident_id; decider và exception_approver theo severity; respond_by = detected_at + respond_minutes
    (ISO UTC, hậu tố Z); notify = id consumer đọc ít nhất một cột bị ảnh hưởng, sắp theo id;
    consulted = các vai trò "C" trong change_raci, sắp theo tên;
    evidence = ["results/gate.json", "results/ci/summary.json", "results/lineage/full/events.jsonl"].
    Severity không có trong charter thì báo ValueError.

    Khi bị kẹt, xem Track 5 Ngày 2 (charter) và Ngày 5 (leo thang).
    """
    raise NotImplementedError("TODO S10: escalation_decision")
