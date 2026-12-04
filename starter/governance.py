import re

from lib.types import (AccessRequest, Classification, Decision, GatewayConnection,
                       PiiSpan, PiiType, Principal)
from lib.vn_codes import PROVINCE_CODES

# Mẫu email cấp sẵn. Mẫu điện thoại và CCCD viết theo bảng trong docs/POLICY.md.
_EMAIL = r"[A-Za-z0-9!#$%&'*+/=?^_\x60{|}~-]+(?:\.[A-Za-z0-9!#$%&'*+/=?^_\x60{|}~-]+)*@[A-Za-z0-9](?:[A-Za-z0-9-]*[A-Za-z0-9])?(?:\.[A-Za-z0-9](?:[A-Za-z0-9-]*[A-Za-z0-9])?)*\.[A-Za-z]{2,63}"
_EMAIL_VALUE = re.compile(rf"\A{_EMAIL}\Z", re.ASCII)
_PHONE_VALUE = re.compile(r"\A(?:0|\+84)[ .-]?[35789](?:[ .-]?[0-9]){8}\Z", re.ASCII)
_NATIONAL_ID_VALUE = re.compile(r"\A[0-9]{12}\Z", re.ASCII)
_EMAIL_SPAN = re.compile(rf"(?<![A-Za-z0-9_.@])(?:{_EMAIL})(?![A-Za-z0-9_@-])", re.ASCII)
_PHONE_SPAN = re.compile(
    r"(?<![A-Za-z0-9_+-])(?:0|\+84)[ .-]?[35789](?:[ .-]?[0-9]){8}"
    r"(?![A-Za-z0-9_])(?!(?:[ .-][0-9]))",
    re.ASCII,
)
_NATIONAL_ID_SPAN = re.compile(r"(?<![A-Za-z0-9_-])[0-9]{12}(?![A-Za-z0-9_-])", re.ASCII)

# Câu lệnh cố định của PEP. Tham số duy nhất là vùng lấy từ Decision.
_QUERY = ("SELECT order_id, region, order_status, amount_vnd, masked_email, delivery_note "
          "FROM serving.orders_agent WHERE region = ? ORDER BY order_id")



def detect_pii(value: str | None) -> PiiType | None:
    """Nhận một giá trị chuỗi hoặc None.
    Trả EMAIL, PHONE, NATIONAL_ID khi toàn giá trị khớp, ngược lại trả None.
    Giá trị trống và mã đơn lẫn trong chuỗi được loại. Xét mã tỉnh cho CCCD.
    Số di động có 9 chữ số sau +84 có thể khớp PHONE, còn hotline 1900 6868 thì không.

    Khi bị kẹt, xem docs/PSEUDOCODE.md và Ch7 s67–s82 và s97.
    """
    if not isinstance(value, str):
        return None
    candidate = value.strip()
    if not candidate:
        return None
    if _EMAIL_VALUE.fullmatch(candidate):
        return "EMAIL"
    if _PHONE_VALUE.fullmatch(candidate):
        return "PHONE"
    if _NATIONAL_ID_VALUE.fullmatch(candidate) and candidate[:3] in PROVINCE_CODES:
        return "NATIONAL_ID"
    return None


def find_pii_spans(text: str) -> list[PiiSpan]:
    """Nhận văn bản tự do, ví dụ ghi chú giao hàng.
    Trả danh sách PiiSpan theo thứ tự vị trí, offset đầu bao gồm và cuối loại trừ.
    Văn bản rỗng cho danh sách rỗng. Bỏ match nằm giữa mã nghiệp vụ và tránh span chồng lấp.
    Chuỗi `Mã 240000` có 0 span. Chuỗi chứa một email độc lập có 1 span.

    Khi bị kẹt, xem docs/PSEUDOCODE.md và Ch7 s67–s82 và s97.
    """
    if not isinstance(text, str) or not text:
        return []
    candidates = []
    for pattern, pii_type in (
        (_EMAIL_SPAN, "EMAIL"), (_PHONE_SPAN, "PHONE"), (_NATIONAL_ID_SPAN, "NATIONAL_ID")
    ):
        for match in pattern.finditer(text):
            if pii_type == "NATIONAL_ID" and detect_pii(match.group()) != "NATIONAL_ID":
                continue
            candidates.append(PiiSpan(match.start(), match.end(), pii_type))

    spans = []
    for span in sorted(candidates, key=lambda item: (item.start, -(item.end - item.start), item.type)):
        if not spans or span.start >= spans[-1].end:
            spans.append(span)
    return spans


def classify_columns(samples: dict[str, list[str | None]],
                     threshold: float = 0.8) -> dict[str, Classification]:
    """Nhận ánh xạ tên cột sang danh sách mẫu và ngưỡng từ 0 đến 1.
    Trả ánh xạ tên cột sang nhãn Classification.
    Bỏ mẫu trống. Cột là restricted khi tỉ lệ giá trị detect_pii nhận ra đạt ngưỡng,
    ngược lại là internal. Khi không có mẫu sử dụng được, mặc định restricted.
    4/5 giá trị khớp ở ngưỡng 0,8 cho nhãn restricted.

    Khi bị kẹt, xem docs/PSEUDOCODE.md và Ch7 s67–s82 và s97.
    """
    if not isinstance(threshold, (int, float)) or isinstance(threshold, bool) or not 0 <= threshold <= 1:
        raise ValueError("Ngưỡng phân loại phải nằm trong [0, 1]")
    result = {}
    for column, values in samples.items():
        usable = [value for value in values if isinstance(value, str) and value.strip()]
        if not usable or sum(detect_pii(value) is not None for value in usable) / len(usable) >= threshold:
            result[column] = "restricted"
        else:
            result[column] = "internal"
    return result


def decide(principal: Principal | None, request: AccessRequest) -> Decision:
    """Nhận principal từ registry hoặc None và một AccessRequest.
    Trả Decision gồm allow, mã nguyên nhân và vùng tin cậy khi cho phép.
    Thiếu principal, sai danh tính hoặc thiếu vùng bị từ chối. Xét đúng thứ tự lý do.
    Ma trận 8 request fixture có 2 allow và 6 deny, trong đó agent NORTH yêu cầu SOUTH bị từ chối.

    Khi bị kẹt, xem docs/PSEUDOCODE.md và Ch7 s67–s82 và s97.
    """
    if principal is None or principal.principal_id != request.principal_id:
        return Decision(False, "UNKNOWN_PRINCIPAL")
    if principal.role != "agent":
        return Decision(False, "ROLE_DENIED")
    if request.action != "read":
        return Decision(False, "ACTION_DENIED")
    if request.resource != "orders_agent":
        return Decision(False, "RESOURCE_DENIED")
    if (principal.region not in {"NORTH", "CENTRAL", "SOUTH"}
            or request.region not in {"NORTH", "CENTRAL", "SOUTH"}
            or request.region != principal.region):
        return Decision(False, "REGION_DENIED")
    return Decision(True, "ALLOW_REGION", principal.region)


def read_orders(con: GatewayConnection, decision: Decision) -> list[dict]:
    """Nhận kết nối gateway và Decision từ PDP.
    Trả hàng của view agent dưới dạng danh sách dict.
    Deny hoặc không có vùng trả danh sách rỗng và không thực thi SQL.
    Khi cho phép: con.execute(_QUERY, [vùng]) trả cursor; cursor.description cho tên cột
    và cursor.fetchall() cho các hàng.
    Trong fixture, một allow NORTH trả 1 hàng 240.000 VND, một deny thực hiện 0 truy vấn.

    Khi bị kẹt, xem docs/PSEUDOCODE.md và Ch7 s67–s82 và s97.
    """
    if not decision.allow or decision.region not in {"NORTH", "CENTRAL", "SOUTH"}:
        return []
    cursor = con.execute(_QUERY, [decision.region])
    names = [column[0] for column in cursor.description]
    return [dict(zip(names, row)) for row in cursor.fetchall()]
