from dataclasses import replace

from lab_api import classify_columns, decide, detect_pii, read_orders
from lib.fixtures import cp5
from lib.harness import access, lineage, pii_metrics
from lib.io import canonical, read_json, read_jsonl, read_yaml
from lib.paths import CONTRACTS, FIXTURES
from lib.types import Decision


def test_detect_pii_16_values():
    for row in read_jsonl(FIXTURES / "cp5/pii_values.jsonl"):
        assert detect_pii(row["value"]) == row["type"], f"Sai nhãn PII {row['id']}"


def test_spans_precision_recall_public():
    result = pii_metrics(read_jsonl(FIXTURES / "pii/vn_pii_public.jsonl"))
    assert min(result["precision"], result["recall"]) >= 0.95, "Precision và recall cần đạt 0,95"


def test_customers_contract_labels():
    columns = read_yaml(CONTRACTS / "customers.odcs.yaml")["schema"][0]["properties"]
    assert {row["name"]: row.get("classification", "restricted") for row in columns} == {
        "customer_id": "internal", "full_name": "restricted", "email": "restricted",
        "phone": "restricted", "national_id": "restricted", "region": "public", "segment": "internal",
    } and all("classification" in row for row in columns), (
        "TODO CP5: customers.odcs.yaml. Mỗi cột cần nhãn policy tường minh"
    )
    labels = classify_columns({"email": ["s@x.invalid"] * 4 + ["x"], "segment": ["retail"],
                               "unclassified": [None]})
    assert labels == {"email": "restricted", "segment": "internal", "unclassified": "restricted"}, (
        "Ngưỡng phân loại và cột không có mẫu cần xử lý đúng"
    )


def test_decide_matrix_8_requests():
    principals, requests, _ = cp5()
    assert [decide(principals.get(req.principal_id), req).reason for req in requests] == [
        "ALLOW_REGION", "ALLOW_REGION", "REGION_DENIED", "REGION_DENIED",
        "RESOURCE_DENIED", "ACTION_DENIED", "ROLE_DENIED", "UNKNOWN_PRINCIPAL",
    ], "So thứ tự quyết định của tám request"


def test_region_from_principal_not_request():
    principals, requests, _ = cp5()
    request = requests[0]
    principal = principals[request.principal_id]
    assert decide(principal, request).region == principal.region, "Vùng ràng buộc lấy từ registry"
    assert not decide(principal, replace(request, region="SOUTH")).allow, "Từ chối vùng tự khai khác vùng cấp"


def test_deny_makes_no_sql_call():
    class Connection:
        def execute(self, *args):
            raise AssertionError("Request bị từ chối không chạy SQL")
    assert read_orders(Connection(), Decision(False, "REGION_DENIED", "NORTH")) == [], "Kết quả deny phải rỗng"


def test_allow_rows_masked_and_region_filtered():
    _, served, calls = access()
    for index, (region, email, order_id) in enumerate(
        [("NORTH", "n***@orders.invalid", "O-1042"), ("SOUTH", "s***@orders.invalid", "O-1044")], 1
    ):
        request = f"req-{index:02}"
        assert calls[request] == 1 and len(served[request]) == 1, "Đi qua một truy vấn có tham số vùng"
        row = served[request][0]
        assert (row["region"], row["order_id"], row["masked_email"]) == (region, order_id, email), (
            "Sai vùng hoặc sai dạng che email"
        )
        assert set(row) == {"order_id", "region", "order_status", "amount_vnd", "masked_email",
                            "delivery_note"}, "Chỉ trả projection được cấp quyền"
        assert "[PHONE]" in row["delivery_note"], "Cần che điện thoại trong ghi chú"


def test_one_audit_line_per_request_with_reason():
    audit, _, calls = access()
    assert len(audit) == len({r["request_id"] for r in audit}) == 8, "Một dòng audit cho mỗi request"
    assert all(row["reason"] for row in audit), "Mỗi quyết định cần mã lý do"
    assert sum(row["decision"] == "ALLOW" for row in audit) == 2, "Ma trận cần hai allow"
    assert all(calls[row["request_id"]] == 0 for row in audit if row["decision"] == "DENY"), (
        "Không chạy SQL khi deny"
    )


def test_no_raw_pii_in_outputs():
    audit, responses, _ = access()
    events, _ = lineage("full")
    evidence = canonical([audit, responses, events])
    people = read_json(FIXTURES / "cp5/customers.json")
    raw_values = [row[k] for row in people for k in ("email", "phone", "national_id")]
    assert all(v not in evidence for v in raw_values + [
        "+84 912.345.678", "delivery@note.invalid", "0912 345 678",
    ]), "Output chứa giá trị PII đầy đủ"


def test_spans_precision_recall_public_partial():
    result = pii_metrics(read_jsonl(FIXTURES / "pii/vn_pii_public.jsonl"))
    assert min(result["precision"], result["recall"]) >= 0.85, "Ngưỡng điểm một nửa là 0,85"
