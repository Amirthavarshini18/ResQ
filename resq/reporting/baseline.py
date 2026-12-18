import json
import re
from pathlib import Path
from typing import Any

from resq.models import Baseline, BaselineError, RecordAssertion, RelationshipRule

_IDENTIFIER = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")


def _validate_table_name(value: object) -> str:
    if not isinstance(value, str):
        raise BaselineError("Each baseline table name must be text.")
    parts = value.split(".")
    if len(parts) not in (1, 2) or not all(_IDENTIFIER.fullmatch(part) for part in parts):
        raise BaselineError(
            f"Invalid table name '{value}'. Use table or schema.table with letters, numbers, and underscores."
        )
    return value


def _validate_column_name(value: object, label: str) -> str:
    if not isinstance(value, str) or not _IDENTIFIER.fullmatch(value):
        raise BaselineError(f"Invalid {label} column name '{value}'.")
    return value


def _validate_record_fields(value: object, label: str) -> dict[str, Any]:
    if not isinstance(value, dict) or not value:
        raise BaselineError(f"Record {label} must be a non-empty object.")
    fields: dict[str, Any] = {}
    for raw_column, expected_value in value.items():
        column = _validate_column_name(raw_column, label)
        try:
            json.dumps(expected_value, allow_nan=False)
        except (TypeError, ValueError) as exc:
            raise BaselineError(f"Record {label} values must be valid JSON values.") from exc
        fields[column] = expected_value
    return fields


def load_baseline(path: Path) -> Baseline:
    try:
        content = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise BaselineError(f"Could not read baseline JSON {path}: {exc}") from exc

    if not isinstance(content, dict) or not isinstance(content.get("tables"), dict):
        raise BaselineError("Baseline must be a JSON object with a 'tables' object.")
    if not content["tables"]:
        raise BaselineError("Baseline 'tables' must contain at least one table.")

    tables: dict[str, int] = {}
    for raw_name, expected_count in content["tables"].items():
        table_name = _validate_table_name(raw_name)
        if isinstance(expected_count, bool) or not isinstance(expected_count, int) or expected_count < 0:
            raise BaselineError(
                f"Expected row count for '{table_name}' must be a whole number zero or greater."
            )
        tables[table_name] = expected_count

    raw_relationships = content.get("relationships", [])
    if not isinstance(raw_relationships, list):
        raise BaselineError("Baseline 'relationships' must be a list.")

    relationships: list[RelationshipRule] = []
    required_keys = {
        "table",
        "column",
        "references_table",
        "references_column",
    }
    for index, raw_relationship in enumerate(raw_relationships, start=1):
        if not isinstance(raw_relationship, dict):
            raise BaselineError(f"Baseline relationship {index} must be an object.")
        if set(raw_relationship) != required_keys:
            raise BaselineError(
                f"Baseline relationship {index} must contain exactly: "
                "table, column, references_table, references_column."
            )
        relationships.append(
            RelationshipRule(
                table=_validate_table_name(raw_relationship["table"]),
                column=_validate_column_name(raw_relationship["column"], "source"),
                references_table=_validate_table_name(raw_relationship["references_table"]),
                references_column=_validate_column_name(
                    raw_relationship["references_column"], "referenced"
                ),
            )
        )

    raw_records = content.get("records", [])
    if not isinstance(raw_records, list):
        raise BaselineError("Baseline 'records' must be a list.")

    records: list[RecordAssertion] = []
    record_keys = {"table", "key", "values"}
    for index, raw_record in enumerate(raw_records, start=1):
        if not isinstance(raw_record, dict):
            raise BaselineError(f"Baseline record check {index} must be an object.")
        if set(raw_record) != record_keys:
            raise BaselineError(
                f"Baseline record check {index} must contain exactly: table, key, values."
            )
        records.append(
            RecordAssertion(
                table=_validate_table_name(raw_record["table"]),
                key=_validate_record_fields(raw_record["key"], "key"),
                values=_validate_record_fields(raw_record["values"], "expected values"),
            )
        )
    return Baseline(tables, tuple(relationships), tuple(records))
