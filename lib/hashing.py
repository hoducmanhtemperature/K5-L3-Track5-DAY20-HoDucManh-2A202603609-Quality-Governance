"""Read release manifests strictly; trust the instructor's copy when grading.

The manifest is the only file inventory. Comparing a submission manifest to an
external trusted copy detects omitted entries without duplicating its paths.
"""
from hashlib import sha256
from pathlib import Path, PurePosixPath
import re

def digest(path):
    return sha256(Path(path).read_bytes()).hexdigest()

def manifest_errors(root, manifest, *, base=None):
    root, manifest = Path(root).resolve(), Path(manifest)
    try:
        lines = manifest.read_text(encoding="utf-8").splitlines()
    except (OSError, UnicodeError):
        return [f"Thiếu hoặc không đọc được danh mục SHA-256 {manifest.name}"]
    errors, entries, seen = [], {}, set()
    if not lines:
        errors.append(f"Danh mục {manifest.name} rỗng")
    for number, line in enumerate(lines, 1):
        match = re.fullmatch(r"([0-9a-f]{64})  (.+)", line)
        if not match:
            errors.append(f"Sai định dạng SHA-256 ở dòng {number} của {manifest.name}")
            continue
        expected, relative = match.groups()
        path = PurePosixPath(relative)
        if (path.is_absolute() or '..' in path.parts or path.as_posix() != relative
                or relative == '.' or ':' in relative or chr(92) in relative):
            errors.append(f"Đường dẫn không an toàn: {relative}")
            continue
        if relative.casefold() in seen:
            errors.append(f"Mục SHA-256 trùng: {relative}")
            continue
        seen.add(relative.casefold()); entries[relative] = expected
    for relative, expected in entries.items():
        target = (root / relative).resolve()
        if not target.is_relative_to(root):
            errors.append(f"Đường dẫn vượt root: {relative}")
            continue
        try:
            actual = digest(target)
        except OSError:
            errors.append(f"Thiếu hoặc không đọc được tệp {relative}")
        else:
            if actual != expected:
                errors.append(f"Sai SHA-256 hoặc thiếu tệp {relative}")
    if base:
        candidate = root / manifest.name if base is True else Path(base)
        try:
            matches = digest(candidate) == digest(manifest)
        except OSError:
            matches = False
        if not matches:
            errors.append(f"Danh mục {manifest.name} đã thay đổi")
    return errors
