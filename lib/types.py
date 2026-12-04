from dataclasses import dataclass, field
from datetime import datetime
from typing import Literal, Protocol

BatchAction = Literal["PASS", "WARN", "QUARANTINE", "HOLD"]
PiiType = Literal["EMAIL", "PHONE", "NATIONAL_ID"]
Classification = Literal["public", "internal", "restricted"]


@dataclass(frozen=True)
class RuleSpec:
    rule_id: str
    dimension: str
    scope: str
    threshold: int
    severity: str
    action: BatchAction


@dataclass(frozen=True)
class RuleResult:
    rule_id: str
    eligible_count: int
    bad_ids: list[str]
    pass_rate: float | None
    outcome: str
    severity: str
    action: BatchAction


@dataclass(frozen=True)
class Event:
    order_id: str
    customer_id: str | None
    status: str
    amount_vnd: object
    currency: str
    event_at: datetime
    source_seq: int
    ingest_id: str
    ingest_ts: datetime
    delivery_note: str = ""

    @property
    def key(self):
        return self.order_id, self.source_seq

    @property
    def payload(self):
        # Every business field counts; ingest_id and ingest_ts describe the
        # receipt, so a resend with new receipt metadata stays a replay.
        # JSON distinguishes integer, float, string and boolean amounts.
        from lib.io import canonical
        return canonical([self.order_id, self.customer_id, self.status,
                          self.amount_vnd, self.currency, self.event_at,
                          self.delivery_note])


@dataclass
class DedupResult:
    kept: list[Event]
    replayed_ids: list[str]
    quarantined_ids: list[str]

    @property
    def decision(self):
        return "HOLD" if self.quarantined_ids else "PASS"


@dataclass
class GateResult:
    decision: str
    reason: str
    group_diffs: list[dict] = field(default_factory=list)
    order_diffs: list[dict] = field(default_factory=list)


@dataclass(frozen=True)
class Contract:
    document: object
    sha256: str


@dataclass(frozen=True)
class Change:
    field: str
    kind: str
    classification: str
    before: object = None
    after: object = None


@dataclass(frozen=True)
class Migration:
    from_version: str
    to_version: str
    aliases: dict[str, str]
    values: dict[str, dict]


@dataclass(frozen=True)
class Approval:
    consumer_id: str
    to_version: str
    candidate_sha256: str


@dataclass(frozen=True)
class Ownership:
    required_consumers: frozenset[str]


@dataclass(frozen=True)
class CiResult:
    decision: str
    reason: str
    fixture_check: str = "SKIPPED"
    changes: list[Change] = field(default_factory=list)


@dataclass(frozen=True)
class RunContext:
    run_id: str
    job_name: str
    event_time: datetime


@dataclass(frozen=True, order=True)
class DatasetRef:
    namespace: str
    name: str
    version: str | None = field(default=None, compare=False)


@dataclass(frozen=True, order=True)
class ColumnRef:
    namespace: str
    name: str
    field: str


@dataclass(frozen=True, order=True)
class ColumnEdge:
    source: ColumnRef
    target: ColumnRef


@dataclass
class ImpactResult:
    coverage: str
    observed_edges: list[ColumnEdge]
    impacts: dict[str, str]
    paths: dict[str, list[ColumnRef]]


@dataclass(frozen=True)
class Principal:
    principal_id: str
    role: str
    region: str | None


@dataclass(frozen=True)
class AccessRequest:
    request_id: str
    principal_id: str
    action: str
    resource: str
    region: str | None = None


@dataclass(frozen=True)
class Decision:
    allow: bool
    reason: str
    region: str | None = None


@dataclass(frozen=True, order=True)
class PiiSpan:
    start: int
    end: int
    type: PiiType


class GatewayConnection(Protocol):
    def execute(self, query: str, parameters: list): ...
