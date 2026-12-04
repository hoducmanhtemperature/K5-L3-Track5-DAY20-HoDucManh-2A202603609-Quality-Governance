"""``python3 -m labkit [ĐƯỜNG_DẪN]``: kiểm hình thức bài Lab 20 trước khi đẩy lên repo nộp bài.

Chỉ soát hình thức: tệp khung còn nguyên, đủ kết quả trong ``results/``, không còn TODO hay ô ``_(điền)_``,
không lộ key. Nội dung đúng hay sai do bộ test và giảng viên chấm. Chạy được bằng bất kỳ Python 3.11+ nào."""
from __future__ import annotations

import argparse
import ast
import json
import re
import subprocess
import sys
from pathlib import Path

STARTER = ["quality.py", "gates.py", "contract_ci.py", "lineage.py", "governance.py"]
BAO_CAO = ["REPORT.md", "REFLECTION.md"]


class KQ:
    def __init__(self):
        self.loi, self.canh_bao, self.dat = [], [], []

    def ok(self, s): self.dat.append(s)
    def err(self, s): self.loi.append(s)
    def warn(self, s): self.canh_bao.append(s)


def nap_root(g: Path):
    """Nạp hàm kiểm của chính lab (run.py, lib/hashing.py chỉ dùng thư viện chuẩn)."""
    if str(g) not in sys.path:
        sys.path.insert(0, str(g))
    import run  # noqa: E402
    from lib.hashing import manifest_errors  # noqa: E402
    return run, manifest_errors


def required_outputs(g: Path):
    """Đọc REQUIRED_OUTPUTS từ lib/results.py mà không import (tệp đó cần PyYAML)."""
    cay = ast.parse((g / "lib/results.py").read_text(encoding="utf-8"))
    for nut in cay.body:
        if isinstance(nut, ast.Assign) and any(getattr(t, "id", "") == "REQUIRED_OUTPUTS" for t in nut.targets):
            return list(ast.literal_eval(nut.value))
    raise ValueError("lib/results.py không có REQUIRED_OUTPUTS")


def kiem_frozen(g: Path, k: KQ, manifest_errors):
    loi = manifest_errors(g, g / "FROZEN.sha256")
    if loi:
        for s in loi[:8]:
            k.err(f"{s} (tệp khung bị sửa; khôi phục bằng git checkout)")
        if len(loi) > 8:
            k.err(f"... và {len(loi) - 8} tệp khung khác")
    else:
        n = len((g / "FROZEN.sha256").read_text(encoding="utf-8").splitlines())
        k.ok(f"FROZEN.sha256: {n} tệp khung còn nguyên")


def kiem_todo(g: Path, k: KQ):
    con = []
    for ten in STARTER:
        p = g / "starter" / ten
        if p.is_file():
            n = len(re.findall(r'NotImplementedError\("TODO', p.read_text(encoding="utf-8")))
            if n:
                con.append(f"starter/{ten} ({n})")
    if con:
        k.err("còn hàm chưa làm (NotImplementedError TODO): " + ", ".join(con))
    else:
        k.ok("starter/*.py: không còn hàm TODO")
    sql = g / "starter/sql/quality.sql"
    if sql.is_file() and re.search(r"--\s*TODO CP1", sql.read_text(encoding="utf-8")):
        k.warn("starter/sql/quality.sql còn dòng '-- TODO CP1'; xóa chú thích khi đã viết xong truy vấn")
    wf = g / ".github/workflows/contracts.yml"
    if wf.is_file() and "TODO CP3" in wf.read_text(encoding="utf-8"):
        k.err(".github/workflows/contracts.yml còn bước TODO CP3 (gọi run.py ci trong job CI)")
    elif wf.is_file():
        k.ok(".github/workflows/contracts.yml: đã thay bước TODO CP3")
    cus = g / "contracts/customers.odcs.yaml"
    if cus.is_file() and "TODO CP5" in cus.read_text(encoding="utf-8"):
        k.err("contracts/customers.odcs.yaml còn TODO CP5: chưa gắn nhãn phân loại cho mọi cột")
    elif cus.is_file():
        k.ok("contracts/customers.odcs.yaml: không còn TODO CP5")


def kiem_ket_qua(g: Path, k: KQ):
    thieu = [n for n in required_outputs(g) if not (g / "results" / n).is_file()]
    if thieu:
        k.err(f"thiếu {len(thieu)} tệp kết quả: " + ", ".join(f"results/{n}" for n in thieu[:6])
              + (" ..." if len(thieu) > 6 else "") + "; chạy `python run.py all` rồi `python evaluate.py`")
    else:
        k.ok("results/: đủ các tệp kết quả bắt buộc")
    p = g / "results/score_public.json"
    if p.is_file():
        try:
            d = json.loads(p.read_text(encoding="utf-8"))
            if "d_points" in d:
                k.ok(f"điểm D công khai: {d['d_points']:g}/{d.get('d_max', 85)} "
                     "(để tham khảo; điểm chính thức do giảng viên chấm)")
            for s in d.get("rule_violations", []):
                k.err(f"evaluate.py ghi vi phạm luật: {s}")
        except ValueError:
            k.err("results/score_public.json không đọc được")


def kiem_bao_cao(g: Path, k: KQ):
    for ten in BAO_CAO:
        p = g / "submission" / ten
        if not p.is_file():
            k.err(f"thiếu submission/{ten}; chạy `python run.py init-report` rồi điền")
            continue
        n = p.read_text(encoding="utf-8").count("_(điền)_")
        if n:
            k.err(f"submission/{ten}: còn {n} ô _(điền)_")
        else:
            k.ok(f"submission/{ten}: đã điền đủ")


def kiem_bao_mat(g: Path, k: KQ, run):
    vi_pham = run.secret_violations(g)
    for s in vi_pham:
        k.err(s)
    if not vi_pham:
        k.ok("không thấy .env hay chuỗi giống key trong repo")
    for s in run.stale_warnings(g):
        k.warn(s)


def kiem_git(g: Path, k: KQ):
    try:
        r = subprocess.run(["git", "status", "--porcelain", "--", "starter", "contracts", ".github", "submission",
                            "results"], cwd=g, capture_output=True, text=True, timeout=30)
    except (FileNotFoundError, subprocess.TimeoutExpired):
        k.warn("không chạy được git; tự kiểm đã commit đủ trước khi nộp")
        return
    if r.returncode:
        k.warn("thư mục này không phải repo Git; bài nộp phải là repo private có commit")
    elif r.stdout.strip():
        k.warn(f"còn {len(r.stdout.strip().splitlines())} thay đổi chưa commit trong starter/, contracts/, "
               ".github/, submission/ hoặc results/")
    else:
        k.ok("các thư mục nộp bài đã commit hết")


def main(argv=None):
    ap = argparse.ArgumentParser(prog="python3 -m labkit", description="Kiểm hình thức bài Lab Ngày 20.")
    ap.add_argument("path", nargs="?", default=".")
    a = ap.parse_args(argv)
    g = Path(a.path).resolve()
    if not (g / "run.py").is_file():
        print(f"  ✗ {g} không phải thư mục lab (không có run.py)")
        return 1
    run, manifest_errors = nap_root(g)
    k = KQ()
    kiem_frozen(g, k, manifest_errors)
    kiem_todo(g, k)
    kiem_ket_qua(g, k)
    kiem_bao_cao(g, k)
    kiem_bao_mat(g, k, run)
    kiem_git(g, k)
    for s in k.dat:
        print("  ✓ " + s)
    for s in k.canh_bao:
        print("  ! " + s)
    for s in k.loi:
        print("  ✗ " + s)
    if k.loi:
        print(f"\nChưa đủ: {len(k.loi)} lỗi hình thức.")
        return 1
    print("\nSẵn sàng nộp.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
