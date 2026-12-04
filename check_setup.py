#!/usr/bin/env python3
"""Kiểm máy trước buổi Ngày 20: Python, venv của uv, các file của lab, chạy thử preflight, test và baseline.

Chạy được bằng bất kỳ Python 3 nào; script tự tìm Python trong `.venv` do `uv sync --locked` tạo ra.
In "Sẵn sàng" là xong. Script chỉ kiểm môi trường, không kiểm bài."""
import os
import subprocess
import sys
from pathlib import Path

G = Path(__file__).resolve().parent
ok = True


def chay(py, *args, timeout=300):
    env = {**os.environ, "PYTHONUTF8": "1"}
    return subprocess.run([str(py), *args], cwd=G, capture_output=True, text=True, timeout=timeout, env=env)


venv = next((p for p in (G / ".venv/bin/python", G / ".venv/Scripts/python.exe") if p.is_file()), None)
# Trong container của lab (Dockerfile), venv nằm ở VIRTUAL_ENV=/opt/venv chứ không ở .venv của repo.
ngoai = Path(os.environ.get("VIRTUAL_ENV", "")) / "bin/python" if os.environ.get("VIRTUAL_ENV") else None
if venv is None and ngoai is not None and ngoai.is_file():
    py = ngoai
    print(f"✓ Dùng venv {ngoai.parent.parent}")
elif venv is None:
    print("✗ Chưa có .venv: chạy `uv sync --locked` trong thư mục repo trước"); ok = False
    py = Path(sys.executable)
else:
    py = venv
    print("✓ Đã có .venv")

r = chay(py, "-c", "import sys; print('%d.%d.%d' % sys.version_info[:3])")
ban = r.stdout.strip()
if r.returncode or not ban:
    print(f"✗ Không chạy được {py}"); ok = False
elif not ((3, 11) <= tuple(map(int, ban.split(".")[:2])) < (3, 14)):
    print(f"✗ Cần Python 3.11, 3.12 hoặc 3.13, venv đang có {ban}: `uv python install 3.12` rồi `uv sync --locked`"); ok = False
else:
    print(f"✓ Python {ban} trong venv")

for f in ["run.py", "evaluate.py", "lab_api.py", "FROZEN.sha256", "data/SHA256SUMS", "pyproject.toml", "uv.lock",
          "contracts/orders.odcs.yaml", "contracts/customers.odcs.yaml", "contracts/quality_rules.yaml",
          "starter/quality.py", "starter/gates.py", "starter/contract_ci.py", "starter/lineage.py",
          "starter/governance.py", "starter/sql/quality.sql", "docs/templates/REPORT_TEMPLATE.md",
          "docs/templates/REFLECTION_TEMPLATE.md", ".github/workflows/contracts.yml"]:
    if not (G / f).exists():
        print(f"✗ Thiếu {f}"); ok = False

if ok:
    buoc = [
        ("run.py preflight", ["run.py", "preflight"]),
        ("bộ test công khai (thu thập)", ["-m", "pytest", "--collect-only", "-q", "tests"]),
        ("run.py baseline", ["run.py", "baseline"]),
    ]
    for ten, args in buoc:
        try:
            r = chay(py, *args)
        except subprocess.TimeoutExpired:
            print(f"✗ {ten} chạy quá 5 phút"); ok = False; continue
        if r.returncode:
            print(f"✗ {ten} lỗi:\n{(r.stdout + r.stderr)[-400:]}"); ok = False
        else:
            print(f"✓ {ten} chạy được")

print("\nSẵn sàng" if ok else "\nChưa sẵn sàng: xem các dòng ✗ ở trên.")
sys.exit(0 if ok else 1)
