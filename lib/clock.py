import re
from datetime import datetime, timezone
from uuid import UUID, uuid5

_NAMESPACE = UUID("1a5248c2-a59e-47c3-888d-cbf57c80880f")


def parse_utc(value: str) -> datetime:
    if not isinstance(value, str) or not re.fullmatch(
        r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}(?:\.[0-9]+)?Z", value
    ):
        raise ValueError("Mốc thời gian phải theo UTC và kết thúc bằng Z")
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def utc(value: datetime) -> str:
    if value.tzinfo is None:
        raise ValueError("Mốc thời gian cần có múi giờ")
    return value.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")


def run_id(batch: str, job: str) -> str:
    return str(uuid5(_NAMESPACE, f"{batch}/{job}"))
