import json
import re
from pathlib import Path

from resq.models import BaselineError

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


def load_baseline(path: Path) -> dict[str, int]:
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
    return tables
