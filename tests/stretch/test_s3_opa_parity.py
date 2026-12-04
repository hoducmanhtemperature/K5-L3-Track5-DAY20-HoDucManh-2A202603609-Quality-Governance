from dataclasses import asdict, replace
import json
import os
from pathlib import Path
import shutil
import subprocess

import pytest

from lab_api import decide
from lib.fixtures import cp5
from lib.paths import ROOT

pytestmark = pytest.mark.stretch


def test_opa_twenty_inputs():
    if "TODO S3" in (ROOT / "policy/orders_authz.rego").read_text(encoding="utf-8"):
        pytest.skip("Stretch S3 chưa làm")
    binary = os.environ.get("LAB_OPA_BIN") or shutil.which("opa")
    if not binary or not Path(binary).is_file():
        pytest.skip("Cần cài OPA và khai báo LAB_OPA_BIN")
    principals, requests, _ = cp5()
    cases = requests + [replace(requests[i % len(requests)], region=region)
                        for i, region in enumerate(("CENTRAL", "NORTH", "SOUTH", None) * 3)]
    for req in cases:
        principal = principals.get(req.principal_id)
        result = decide(principal, req)
        raw = json.dumps({"principal": asdict(principal) if principal else None,
                          "request": asdict(req)})
        process = subprocess.run([binary, "eval", "-I", "-d", str(ROOT / "policy/orders_authz.rego"),
                                  "data.orders_authz"], text=True, input=raw,
                                 capture_output=True, check=True)
        got = json.loads(process.stdout)["result"][0]["expressions"][0]["value"]
        assert (got["allow"], got["reason"], got.get("region")) == (
            result.allow, result.reason, result.region), f"Lệch quyết định OPA cho {req.request_id}"
