import csv
import json
import os
from dataclasses import asdict, is_dataclass
from datetime import date, datetime
from pathlib import Path
from tempfile import NamedTemporaryFile

import yaml

from lib.clock import utc


def json_default(obj):
    if is_dataclass(obj):
        return asdict(obj)
    if isinstance(obj, datetime):
        return utc(obj)
    if isinstance(obj, date):
        return obj.isoformat()
    if isinstance(obj, (set, frozenset)):
        return sorted(obj)
    raise TypeError(type(obj).__name__)


def canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"),
                      allow_nan=False, default=json_default)


def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def read_jsonl(path):
    return [json.loads(line) for line in Path(path).read_text(encoding="utf-8").splitlines()
            if line.strip()]


def read_csv(path):
    with Path(path).open(newline="", encoding="utf-8") as stream:
        return list(csv.DictReader(stream))


def read_yaml(path):
    return yaml.safe_load(Path(path).read_text(encoding="utf-8"))


def write_text(path, content):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(dir=path.parent, mode="w", encoding="utf-8", newline="\n",
                            delete=False) as stream:
        stream.write(content)
    os.replace(stream.name, path)


def write_json(path, value):
    write_text(path, json.dumps(value, ensure_ascii=False, indent=2,
                                default=json_default, allow_nan=False) + "\n")


def write_jsonl(path, values):
    write_text(path, "".join(canonical(value) + "\n" for value in values))
