from lib.types import BatchAction, RuleResult, RuleSpec


_ACTION_RANK = {"PASS": 0, "WARN": 1, "QUARANTINE": 2, "HOLD": 3}


def summarize_rule(rule: RuleSpec, eligible_count: int, bad_ids: list[str]) -> RuleResult:
    """Nhận đặc tả rule, số đơn vị đủ điều kiện và danh sách ID lỗi có thể lặp.
    Trả RuleResult có ID chuẩn hóa, tỷ lệ đạt, outcome, severity và action.
    Mẫu số 0 cho NO_DATA và tỷ lệ None. Báo lỗi nếu số ID lỗi phân biệt vượt mẫu số.
    Q01 có 2/3 đơn vị lỗi, tỷ lệ đạt là 1/3. Q06 có 1/20 đơn vị lỗi vẫn đạt 0,95.

    Khi bị kẹt, xem docs/PSEUDOCODE.md và Ch2 s9–s19 và Ch3 s20–s31.
    """
    if type(eligible_count) is not int or eligible_count < 0:
        raise ValueError("Mẫu số phải là số nguyên không âm")

    normalized_ids = sorted(set(bad_ids))
    if len(normalized_ids) > eligible_count:
        raise ValueError("Số đơn vị lỗi vượt mẫu số")

    if eligible_count == 0:
        outcome = "NO_DATA"
        pass_rate = None
        action: BatchAction = "WARN" if rule.severity == "WARN" else "HOLD"
    else:
        passed = eligible_count - len(normalized_ids)
        outcome = "PASS" if passed * 100 >= rule.threshold * eligible_count else "FAIL"
        pass_rate = passed / eligible_count
        action = "PASS" if outcome == "PASS" else rule.action

    return RuleResult(rule.rule_id, eligible_count, normalized_ids, pass_rate,
                      outcome, rule.severity, action)


def decide_action(results: list[RuleResult]) -> BatchAction:
    """Nhận danh sách RuleResult của cùng lô.
    Trả BatchAction nghiêm trọng nhất theo thứ tự của rule.
    Danh sách rỗng trả PASS.
    Một kết quả WARN và một kết quả QUARANTINE cho action QUARANTINE.

    Khi bị kẹt, xem docs/PSEUDOCODE.md và Ch2 s9–s19 và Ch3 s20–s31.
    """
    if not results:
        return "PASS"
    return max((result.action for result in results), key=_ACTION_RANK.__getitem__)
