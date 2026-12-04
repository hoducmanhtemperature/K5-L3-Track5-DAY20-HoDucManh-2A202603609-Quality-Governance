from yaml import YAMLError

from jsonschema import Draft202012Validator

from lib.hashing import digest
from lib.io import read_json, read_jsonl, read_yaml
from lib.paths import SCHEMAS
from lib.types import Approval, Contract, Migration, Ownership

_TYPE_CHECKS = {
    "int": lambda v: type(v) is int and -(2**31) <= v < 2**31,
    "bigint": lambda v: type(v) is int and -(2**63) <= v < 2**63,
    "varchar": lambda v: isinstance(v, str),
    "boolean": lambda v: type(v) is bool,
}


def load_contract(path):
    try:
        return Contract(read_yaml(path), digest(path))
    except (OSError, UnicodeError, ValueError, YAMLError):
        return Contract(None, "")


def contract_columns(contract):
    return {col["name"]: col for col in contract.document["schema"][0]["properties"]}


def contract_primary_key(contract):
    columns = contract_columns(contract)
    return tuple(name for name, col in sorted(
        columns.items(), key=lambda item: item[1].get("primaryKeyPosition", 0))
        if col.get("primaryKey"))


def logical_type(column):
    name = column["logicalType"]
    if name == "integer" and column.get("physicalType", "").lower() == "bigint":
        return "bigint"
    return {"string": "varchar", "integer": "int"}.get(name, name)


def enum(column):
    if "enum" in column:
        return [item["value"] for item in column["enum"]]
    return column.get("logicalTypeOptions", {}).get("enum")


def valid_contract(contract):
    validator = Draft202012Validator(read_json(SCHEMAS / "odcs-subset-3.2.0.json"))
    if not validator.is_valid(contract.document):
        return False
    properties = contract.document["schema"][0]["properties"]
    cols = contract_columns(contract)
    key = contract_primary_key(contract)
    positions = [cols[name].get("primaryKeyPosition", 0) for name in key]
    return (len(cols) == len(properties) and bool(key) and len(set(positions)) == len(key)
            and all(cols[name].get("required") for name in key)
            and all(enum(col) is None or all(_TYPE_CHECKS[logical_type(col)](v) for v in enum(col))
                    for col in properties))


def version(contract):
    return tuple(map(int, contract.document["version"].split(".")))


def migration_matches(base, proposed, migration):
    if migration is None or (migration.from_version, migration.to_version) != (
        base.document["version"], proposed.document["version"]
    ):
        return False
    old, new = contract_columns(base), contract_columns(proposed)
    removed, added = old.keys() - new.keys(), new.keys() - old.keys()
    if not set(migration.aliases) <= removed or not set(migration.aliases.values()) <= added:
        return False
    if len(set(migration.aliases.values())) != len(migration.aliases):
        return False
    # A drop/add pair with the same type and domain requires an explicit alias.
    for source in removed:
        likely = {target for target in added if logical_type(old[source]) == logical_type(new[target])
                  and enum(old[source]) == enum(new[target])}
        if likely and migration.aliases.get(source) not in likely:
            return False
    if not migration.values.keys() <= migration.aliases.keys():
        return False
    for source, target in migration.aliases.items():
        mapping = migration.values.get(source)
        allowed = enum(old[source])
        destination = enum(new[target])
        if allowed is not None and (not isinstance(mapping, dict) or set(mapping) != set(allowed)):
            return False
        if mapping and any(not _TYPE_CHECKS[logical_type(new[target])](v)
                           or (destination is not None and v not in destination)
                           for v in mapping.values()):
            return False
    return True


def fixture_valid(proposed, rows, migration=None):
    if not rows:
        return False
    columns = contract_columns(proposed)
    primary_key = contract_primary_key(proposed)
    seen = set()
    for row in rows:
        if not isinstance(row, dict):
            return False
        aliases = migration.aliases if migration else {}
        if set(row) - columns.keys() - aliases.keys():
            return False
        for name, col in columns.items():
            value = row.get(name)
            if value is None:
                if col.get("required"):
                    return False
            elif not _TYPE_CHECKS[logical_type(col)](value) or (enum(col) is not None
                                                               and value not in enum(col)):
                return False
        key = tuple(row[name] for name in primary_key)
        if key in seen:
            return False
        seen.add(key)
        for source, target in aliases.items():
            value = row.get(source)
            mapping = migration.values.get(source, {})
            if value is not None and (not isinstance(value, (str, int, bool))
                                      or mapping.get(value, value) != row.get(target)):
                return False
            if mapping and row.get(target) not in mapping.values():
                return False
    return True


def load_migration(path):
    if path is None or not path.is_file():
        return None
    try:
        raw = read_json(path)
        migration = Migration(**raw)
        if (not isinstance(migration.aliases, dict) or not isinstance(migration.values, dict)
                or any(not isinstance(mapping, dict) for mapping in migration.values.values())
                or any(not isinstance(key, str) or not isinstance(value, str)
                       for key, value in migration.aliases.items())):
            return None
        return migration
    except (ValueError, TypeError):
        return None


def load_approvals(path):
    return [Approval(**row) for row in read_json(path)]


def load_ownership(path):
    return Ownership(frozenset(row["id"] for row in read_yaml(path)["consumers"]
                               if row["approval_required"]))


def load_ci_inputs(base, proposed, migration, approvals, ownership, rows):
    return (load_contract(base), load_contract(proposed), load_migration(migration),
            load_approvals(approvals), load_ownership(ownership),
            read_jsonl(rows) if rows and rows.is_file() else [])
