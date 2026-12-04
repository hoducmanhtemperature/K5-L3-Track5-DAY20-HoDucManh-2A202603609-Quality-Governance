from copy import deepcopy
import re
import subprocess
import sys
import shlex
from xml.etree import ElementTree

import pytest

from lab_api import classify_changes, required_bump
from lib.contracts import load_contract
from lib.harness import ci_matrix
from lib.paths import CONTRACTS, FIXTURES, ROOT
from lib.types import Contract
from lib.io import read_yaml
from run import make_parser


def test_classify_rename_is_two_breaking_changes():
    base = load_contract(CONTRACTS / "orders.odcs.yaml")
    proposed = load_contract(FIXTURES / "cp3/minor_rename.odcs.yaml")
    changes = classify_changes(base, proposed)
    assert {(item.field, item.kind, item.classification) for item in changes} == {
        ("status", "REMOVE", "BREAKING"), ("order_status", "ADD", "BREAKING"),
    } and required_bump(changes) == "major", "Đổi tên phải tính mất cột và thêm cột"


def test_compatible_changes():
    base = load_contract(CONTRACTS / "orders.odcs.yaml")
    doc = deepcopy(base.document)
    props = doc["schema"][0]["properties"]
    props.append({"name": "region", "logicalType": "varchar"})
    props[3]["logicalType"] = "bigint"
    props[2]["enum"].append({"value": "returned"})
    props[1]["description"] = "Example"
    changes = classify_changes(base, Contract(doc, ""))
    assert {item.kind for item in changes} == {"ADD", "TYPE", "ENUM", "DESCRIPTION"}, "Thiếu thay đổi"
    assert all(item.classification == "COMPATIBLE" for item in changes), "Sai phân loại tương thích"
    assert required_bump(changes) == "minor", "Thêm cột optional cần tăng minor"


def _drop(old, new):
    new.pop()


def _add_required(old, new):
    new.append({"name": "channel", "logicalType": "string", "required": True})


def _optional_to_required(old, new):
    old[4]["required"] = False


def _narrow_type(old, new):
    old[3]["logicalType"] = "bigint"


def _other_type(old, new):
    new[1]["logicalType"] = "integer"


def _narrow_enum(old, new):
    new[2]["enum"].remove({"value": "cancelled"})


def _primary_key(old, new):
    del new[0]["primaryKey"], new[0]["primaryKeyPosition"]
    new[1].update(primaryKey=True, primaryKeyPosition=1)


BREAKING_ROWS = {
    "drop": _drop, "add_required": _add_required, "optional_to_required": _optional_to_required,
    "narrow_type": _narrow_type, "other_type": _other_type, "narrow_enum": _narrow_enum,
    "primary_key": _primary_key,
}


def _pair(edit):
    base = load_contract(CONTRACTS / "orders.odcs.yaml")
    old, new = deepcopy(base.document), deepcopy(base.document)
    edit(old["schema"][0]["properties"], new["schema"][0]["properties"])
    return Contract(old, ""), Contract(new, "")


@pytest.mark.parametrize("name", BREAKING_ROWS, ids=list(BREAKING_ROWS))
def test_breaking_rows(name):
    changes = classify_changes(*_pair(BREAKING_ROWS[name]))
    assert any(item.classification == "BREAKING" for item in changes) and required_bump(changes) == "major", (
        f"Ca {name} là thay đổi phá tương thích theo docs/CONTRACT_RULES.md"
    )


def test_required_to_optional_is_compatible():
    changes = classify_changes(*_pair(lambda old, new: new[4].update(required=False)))
    assert changes and all(item.classification == "COMPATIBLE" for item in changes), (
        "required thành optional là thay đổi tương thích"
    )
    assert required_bump(changes) == "minor", "required thành optional cần tăng minor"


def test_minor_rename_blocked(tmp_path):
    result = ci_matrix(tmp_path)["minor_rename"]
    assert (result.decision, result.reason) == ("BLOCK", "BREAKING_REQUIRES_MAJOR"), "Thiếu chặn minor"


def test_major_unapproved_blocked(tmp_path):
    result = ci_matrix(tmp_path)["major_unapproved"]
    assert (result.decision, result.reason) == ("BLOCK", "MISSING_CONSUMER_APPROVAL"), "Thiếu phê duyệt"


def test_major_approved_passes_with_fixture(tmp_path):
    result = ci_matrix(tmp_path)["major_approved"]
    assert (result.decision, result.reason, result.fixture_check) == ("PASS", "MIGRATION_VERIFIED", "PASS"), (
        "Major hợp lệ cần chạy và đạt fixture"
    )


def test_fixture_skipped_when_blocked_early(tmp_path):
    results = ci_matrix(tmp_path)
    assert all(results[name].fixture_check == "SKIPPED" for name in ("minor_rename", "major_unapproved")), (
        "Không chạy fixture khi kiểm trước đã chặn"
    )


def test_junit_three_cases_two_failures(tmp_path):
    ci_matrix(tmp_path)
    root = ElementTree.parse(tmp_path / "results.xml")
    assert len(root.findall("testcase")) == 3, "JUnit cần đủ ba ca"
    failures = {node.get("message") for node in root.findall("testcase/failure")}
    assert failures == {"BREAKING_REQUIRES_MAJOR", "MISSING_CONSUMER_APPROVAL"}, "Sai reason JUnit"
    code = subprocess.run([sys.executable, "run.py", "ci", "--proposed",
                           str(FIXTURES / "cp3/minor_rename.odcs.yaml"),
                           "--out", str(tmp_path / "one")], cwd=ROOT).returncode
    assert code == 2, "CI bị chặn cần mã thoát 2"


def test_workflow_reads_registry_from_base():
    workflow = read_yaml(ROOT / ".github/workflows/contracts.yml")
    assert workflow["permissions"] == {"contents": "read"}, "Giới hạn quyền đọc nội dung"
    assert "pull_request" in workflow.get("on", workflow.get(True, {})), "Cần sự kiện pull_request"
    steps = workflow["jobs"]["contract-gate"]["steps"]
    for step in steps:
        if "uses" in step:
            assert re.search(r"@[0-9a-f]{40}$", step["uses"]), "Ghim action bằng SHA"
    checkouts = [step["with"] for step in steps if step.get("uses", "").startswith("actions/checkout@")]
    assert [entry["path"] for entry in checkouts] == ["base", "head"], "Tách checkout base và head"
    for ref, side in zip(checkouts, ("base", "head")):
        assert f"pull_request.{side}.sha" in ref["ref"] and ref["persist-credentials"] is False, (
            "Checkout theo SHA và bỏ thông tin xác thực"
        )
    commands = {index: [text for text in step.get("run", "").replace("\\\n", " ").splitlines()
                        if "run.py ci " in text and not text.lstrip().startswith("#")]
                for index, step in enumerate(steps)}
    found = [(steps[index], lines[0]) for index, lines in commands.items() if lines]
    assert found, "TODO CP3: contracts.yml. Chưa có lệnh python run.py ci trong workflow"
    gate, line = found[0]
    assert gate.get("working-directory") == "base", "TODO CP3: contracts.yml. CLI phải chạy trong base"
    args = make_parser().parse_args(shlex.split(line.split("run.py", 1)[1], comments=True))
    for name, trusted in [("base", "contracts/orders.odcs.yaml"), ("approvals", "contracts/approvals.json"),
                          ("ownership", "contracts/ownership.yaml"), ("out", "results/ci")]:
        value = getattr(args, name)
        assert value is None or value.as_posix() == trusted, f"--{name} phải trỏ tới {trusted} trong base"
    for name in ("proposed", "migration", "rows"):
        value = getattr(args, name)
        assert value is not None and value.as_posix().startswith("../head/"), f"--{name} phải đọc từ head"
    assert any(step.get("if") == "always()" and step.get("with", {}).get("path", "").endswith("results.xml")
               for step in steps), "JUnit cần được tải lên khi gate bị chặn"
