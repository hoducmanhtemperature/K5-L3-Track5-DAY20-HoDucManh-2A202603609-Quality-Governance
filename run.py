import argparse
from importlib.metadata import PackageNotFoundError, version
import os
from pathlib import Path
import re
import secrets
import shutil
import socket
import subprocess
import sys
from tempfile import TemporaryDirectory
import tomllib


class LabParser(argparse.ArgumentParser):
    def error(self, message):
        self.print_usage(sys.stderr)
        self.exit(2, "Tham số không hợp lệ. Xem trợ giúp bằng --help.\n")


def dot_env(path):
    if not path.is_file():
        return {}
    result = {}
    for line in path.read_text(encoding="utf-8-sig").splitlines():
        name, sep, value = line.partition("=")
        if sep and name.strip() and not name.lstrip().startswith("#"):
            # Cắt comment trước khi strip để giá trị trống kèm comment vẫn là chuỗi rỗng.
            value = value.strip() if value.lstrip()[:1] in ("'", '"') else (
                re.split(r"(?:^|\s+)#", value, maxsplit=1)[0].strip())
            result[name.strip().removeprefix("export ").strip()] = (
                re.split(r"(?<=['\"])\s+#", value, maxsplit=1)[0].strip("'\""))
    return result


def lab_env(root):
    return dot_env(root / ".env") | dict(os.environ)


def ports(env):
    base = int(env.get("LAB_PORT_BASE", "29200"))
    if not 1 <= base <= 65532:
        raise ValueError("LAB_PORT_BASE nằm ngoài dải cổng")
    return [base + i for i in (1, 2, 3)]


def free_ports(numbers):
    errors = []
    for number in numbers:
        with socket.socket() as sock:
            try:
                sock.bind(("127.0.0.1", number))
            except OSError:
                errors.append(f"Cổng 127.0.0.1:{number} đang bận")
    return errors


def expected_versions(root):
    toml = tomllib.loads((root / "pyproject.toml").read_text(encoding="utf-8"))
    pins = toml["project"]["dependencies"] + toml["dependency-groups"]["dev"]
    return dict(pin.split("==", 1) for pin in pins)


def preflight(root, json_output=False):
    errors = []
    installed = {}
    if not (3, 11) <= sys.version_info[:2] < (3, 14):
        errors.append("Yêu cầu Python 3.11, 3.12 hoặc 3.13")
    for name, pin in expected_versions(root).items():
        try:
            installed[name] = version(name)
            if installed[name] != pin:
                errors.append(f"Sai phiên bản {name}. Yêu cầu {pin}")
        except PackageNotFoundError:
            if name in ("pytest", "pytest-timeout"):
                continue
            errors.append(f"Thiếu gói {name}. Chạy uv sync --locked")
    env = lab_env(root)
    if env.get("LLM_MODE", "mock") == "mock" and any(
        dot_env(root / ".env").get(name) for name in ("OPENROUTER_API_KEY", "LLM_API_KEY")
    ):
        errors.append("Cần để trống key trong .env khi chạy mock")
    try:
        errors.extend(free_ports(ports(env)))
    except ValueError:
        errors.append("LAB_PORT_BASE không hợp lệ")
    try:
        from lib.db import database
        from lib.hashing import manifest_errors
        from lib.io import read_yaml, write_json

        read_yaml(root / "contracts/quality_rules.yaml")
        errors.extend(manifest_errors(root, root / "data/SHA256SUMS"))
        (root / ".work").mkdir(exist_ok=True)
        with TemporaryDirectory(dir=root / ".work") as scratch:
            with database(Path(scratch) / "preflight.duckdb") as con:
                con.execute("SELECT 1").fetchone()
        result = {"status": "OK" if not errors else "ERROR",
                  "python": ".".join(map(str, sys.version_info[:3])),
                  "versions": installed, "errors": errors}
        write_json(root / "results/preflight.json", result)
        if json_output:
            from lib.io import canonical
            print(canonical(result))
        else:
            print(result["status"], ", ".join(f"{key} {value}" for key, value in installed.items()))
            for error in errors:
                print(error, file=sys.stderr)
        return int(bool(errors))
    except Exception as error:
        print(f"CHƯA ĐẠT môi trường: {type(error).__name__}. Kiểm tra gói và quyền ghi.", file=sys.stderr)
        return 1


def compose(root, action):
    env = lab_env(root)
    project = env.get("COMPOSE_PROJECT_NAME", "t2d20")
    if not re.fullmatch(r"t2d20|vin-t2d20-[a-z0-9][a-z0-9-]*", project):
        raise ValueError("Tên Compose project phải thuộc t2d20")
    keys = ("LAB_MARQUEZ_API_PORT", "LAB_MARQUEZ_ADMIN_PORT", "LAB_MARQUEZ_WEB_PORT")
    numbers = ports(env)
    env.update(dict(zip(keys, map(str, numbers))))
    if not env.get("POSTGRES_PASSWORD"):
        env["POSTGRES_PASSWORD"] = secrets.token_hex(16)
    base = ["docker", "compose", "-p", project, "--profile", "marquez"]
    if action == "up":
        errors = free_ports(numbers)
        if errors:
            print("\n".join(errors), file=sys.stderr)
            return 1
    commands = {"up": ["up", "-d", "--wait"], "down": ["down", "-v"], "status": ["ps"]}
    return int(subprocess.run(base + commands[action], cwd=root, env=env).returncode != 0)


def secret_violations(root):
    flagged = []
    if (root / ".env").is_file():
        try:
            tracked = subprocess.run(["git", "ls-files", "--", ".env"], cwd=root,
                                     capture_output=True, text=True)
        except FileNotFoundError:
            tracked = None
        if tracked is None or tracked.returncode or tracked.stdout.strip():
            flagged.append("Phát hiện .env trong bản nộp")
    key_pattern = re.compile(
        rb"sk-or-v1-[a-zA-Z0-9_-]{16,}|sk-(?:proj-|live-)?[a-zA-Z0-9_-]{32,}"
        rb"|(?m:^[ \t]*(?:export )?(?:OPENROUTER_API_KEY|LLM_API_KEY)\s*=\s*[\x22\x27]?[a-zA-Z0-9_-]{20,})")
    excluded = {".git", ".work", ".cache", ".pytest_cache", "__pycache__"}
    for folder, dirs, names in os.walk(root):
        dirs[:] = [name for name in dirs if name not in excluded and not name.startswith(".venv")]
        for name in names:
            path = Path(folder) / name
            if path.is_symlink():
                continue
            if path.suffix in {".duckdb", ".sqlite"} or path.name == ".env":
                continue
            if path.stat().st_size <= 8_000_000 and key_pattern.search(path.read_bytes()):
                flagged.append(f"Phát hiện chuỗi giống key trong {path.relative_to(root)}")
    return flagged


def stale_warnings(root):
    """Cảnh báo không chặn: kết quả chưa gắn commit hoặc cũ hơn mã đã sửa."""
    import json

    score = root / "results/score_public.json"
    if not score.is_file():
        return []
    warnings = []
    try:
        commit = json.loads(score.read_text(encoding="utf-8")).get("commit")
    except ValueError:
        return ["results/score_public.json không đọc được"]
    if commit == "0" * 40:
        warnings.append("results/score_public.json chưa gắn commit Git")
    edited = [*(root / "starter").rglob("*.py"), *(root / "starter").rglob("*.sql"),
              root / "contracts/customers.odcs.yaml"]
    if any(path.is_file() and path.stat().st_mtime > score.stat().st_mtime for path in edited):
        warnings.append("Mã được sửa sau lần chấm. Chạy lại run.py all và evaluate.py")
    return warnings


def submit_check(root):
    from lib.hashing import manifest_errors
    from lib.results import REQUIRED_OUTPUTS

    issues = manifest_errors(root, root / "FROZEN.sha256")
    issues += secret_violations(root)
    for name in REQUIRED_OUTPUTS:
        if not (root / "results" / name).is_file():
            issues.append(f"Thiếu results/{name}")
    for name in ("REPORT.md", "REFLECTION.md"):
        path = root / "submission" / name
        if not path.is_file():
            issues.append(f"Thiếu submission/{name}")
        elif "_(điền)_" in path.read_text(encoding="utf-8"):
            issues.append(f"Còn ô cần điền trong submission/{name}")
    for issue in issues:
        print(issue)
    for warning in stale_warnings(root):
        print(f"CẢNH BÁO: {warning}")
    if not issues:
        print("SẴN SÀNG NỘP (không phải điểm chính thức)")
    return int(bool(issues))


def make_parser():
    parser = LabParser(description="Điều khiển lab t2d20")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("preflight", help="Kiểm tra môi trường").add_argument("--json", action="store_true")
    sub.add_parser("check", help="Kiểm tra checkpoint").add_argument(
        "checkpoint", choices=[f"CP{i}" for i in range(1, 6)])
    for cmd in ("test", "all", "up", "down", "status", "init-report", "submit-check", "clean", "baseline"):
        sub.add_parser(cmd)
    run = sub.add_parser("run", help="Chạy một ca dữ liệu")
    run.add_argument("--case", required=True, choices=("fixture", "integration", "scale", "hold",
                                                       "replay", "conflict", "good"))
    run.add_argument("--data-dir", type=Path)
    run.add_argument("--out", type=Path)
    matrix = sub.add_parser("ci-matrix", help="Chạy ba ca tương thích")
    matrix.add_argument("--out", type=Path)
    ci = sub.add_parser("ci", help="Kiểm hợp đồng đề xuất")
    for name in ("base", "proposed", "migration", "approvals", "ownership", "rows", "out"):
        ci.add_argument("--" + name, type=Path, required=name == "proposed")
    return parser


def main():
    args = make_parser().parse_args()
    root = Path(__file__).resolve().parent
    command = args.command
    try:
        if command == "preflight":
            return preflight(root, args.json)
        if command == "test":
            return subprocess.call([sys.executable, "-m", "pytest", "-q", "-m",
                                    "not docker and not live and not gpu"], cwd=root)
        if command == "check":
            paths = sorted((root / "tests").glob(f"test_cp{args.checkpoint[-1]}_*.py"))
            (root / ".work").mkdir(exist_ok=True)
            with TemporaryDirectory(dir=root / ".work") as temp:
                code = subprocess.call([sys.executable, "-m", "pytest", "-v", "--tb=short", "--basetemp",
                                        temp, *map(str, paths)], cwd=root)
            if code:
                print(f"CHƯA ĐẠT {args.checkpoint}. Xem phép kiểm lỗi và fixture tương ứng.")
            else:
                print(f"ĐẠT {args.checkpoint}")
            return 1 if code else 0
        if command in {"up", "down", "status"}:
            return compose(root, command)
        if command == "init-report":
            for name in ("REPORT", "REFLECTION"):
                target = root / "submission" / f"{name}.md"
                target.parent.mkdir(exist_ok=True)
                if not target.exists():
                    shutil.copyfile(root / "docs/templates" / f"{name}_TEMPLATE.md", target)
            return 0
        if command == "clean":
            for rel in (".work", "runs", ".cache", ".pytest_cache"):
                shutil.rmtree(root / rel, ignore_errors=True)
            for folder, dirs, _ in os.walk(root):
                dirs[:] = [name for name in dirs if name != ".git" and not name.startswith(".venv")]
                if "__pycache__" in dirs:
                    shutil.rmtree(Path(folder) / "__pycache__")
                    dirs.remove("__pycache__")
            return 0
        if command == "submit-check":
            return submit_check(root)

        import lab_api as api
        from lib import harness
        from lib.contracts import load_ci_inputs
        from lib.io import write_json
        from lib.junit import write_junit
        from lib.paths import CONTRACTS, DATA, RESULTS, WORK

        if command == "baseline":
            data = harness.baseline()
            write_json(RESULTS / "baseline.json", data)
            print("O-1042 được cộng thành 480.000 VND trong Gold ngây thơ.")
            return 0
        if command == "ci-matrix":
            result = harness.ci_matrix(args.out or RESULTS / "ci")
            expected = ["BREAKING_REQUIRES_MAJOR", "MISSING_CONSUMER_APPROVAL", "MIGRATION_VERIFIED"]
            return 0 if [item.reason for item in result.values()] == expected else 2
        if command == "ci":
            result = api.contract_gate(*load_ci_inputs(
                args.base or CONTRACTS / "orders.odcs.yaml", args.proposed, args.migration,
                args.approvals or CONTRACTS / "approvals.json",
                args.ownership or CONTRACTS / "ownership.yaml", args.rows,
            ))
            out = args.out or RESULTS / "ci"
            write_json(out / "summary.json", result)
            write_junit(out / "results.xml", {"contract": result})
            print(f"{result.decision} {result.reason}")
            return 0 if result.decision == "PASS" else 2
        WORK.mkdir(exist_ok=True)
        with TemporaryDirectory(dir=WORK, prefix="pipeline-") as scratch:
            work = Path(scratch)
            if command == "all":
                passed = harness.everything(RESULTS, work, DATA / "integration")
                print("ĐẠT cổng công bố" if passed else "CHƯA ĐẠT cổng công bố")
                return 0 if passed else 2
            if command == "run":
                out = args.out or RESULTS
                if args.case in ("integration", "scale"):
                    data = harness.integration(args.data_dir or DATA / "integration", work, batch=args.case)
                    write_json(out / "integration.json", data["counts"])
                    write_json(out / "gate.json", {key: data[key] for key in ("hold", "good")})
                    decision = data["good"]["decision"]
                else:
                    data = harness.fixture_gate(args.case, work)
                    write_json(out / "gate.json", data)
                    decision = data["decision"]
                print(decision)
                return 0 if decision == "PUBLISH" else 2
    except Exception as error:
        print(f"CHƯA ĐẠT: {type(error).__name__}: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    import os as _os, subprocess as _subprocess, sys as _sys

    # Windows defaults to a legacy code page; restart in UTF-8 mode so Vietnamese text prints and loads.
    if _sys.platform == "win32" and not _sys.flags.utf8_mode:
        _os.environ["PYTHONUTF8"] = "1"
        raise SystemExit(_subprocess.call([_sys.executable, "-X", "utf8", *_sys.argv]))

if __name__ == "__main__":
    raise SystemExit(main())
