import json
import re
from typing import Any

from docker.models.containers import Container

from resq.databases.base import CommandResult
from resq.models import RecordAssertion, RelationshipRule

_IDENTIFIER = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")


def _output_text(output: Any) -> str:
    if isinstance(output, tuple):
        stdout, stderr = output
        parts = [part.decode("utf-8", errors="replace") for part in (stdout, stderr) if part]
        return "\n".join(parts).strip()
    if isinstance(output, bytes):
        return output.decode("utf-8", errors="replace").strip()
    return str(output).strip()


def _run(container: Container, command: list[str]) -> CommandResult:
    result = container.exec_run(command, user="postgres", demux=True)
    return CommandResult(exit_code=result.exit_code, output=_output_text(result.output))


def _quoted_table_name(table_name: str) -> str:
    parts = table_name.split(".")
    if len(parts) == 1:
        parts.insert(0, "public")
    if len(parts) != 2 or not all(_IDENTIFIER.fullmatch(part) for part in parts):
        raise ValueError(
            f"Invalid table name '{table_name}'. Use a table name or schema.table with letters, numbers, and underscores."
        )
    return ".".join(f'"{part}"' for part in parts)


def _quoted_column_name(column_name: str) -> str:
    if not _IDENTIFIER.fullmatch(column_name):
        raise ValueError(f"Invalid column name '{column_name}'.")
    return f'"{column_name}"'


def _jsonb_literal(value: Any) -> str:
    serialized = json.dumps(value, separators=(",", ":"), allow_nan=False)
    tag = "resq_json"
    while f"${tag}$" in serialized:
        tag += "_"
    return f"${tag}${serialized}${tag}$::jsonb"


class PostgresAdapter:
    def restore(self, container: Container, backup_path: str, suffix: str) -> CommandResult:
        if suffix.lower() == ".sql":
            command = [
                "psql",
                "--no-psqlrc",
                "--set",
                "ON_ERROR_STOP=1",
                "--username=resq",
                "--dbname=resq",
                "--file",
                backup_path,
            ]
        elif suffix.lower() == ".dump":
            command = [
                "pg_restore",
                "--exit-on-error",
                "--no-owner",
                "--no-privileges",
                "--username=resq",
                "--dbname=resq",
                backup_path,
            ]
        else:
            raise ValueError("PostgreSQL backup must end in .dump or .sql.")
        return _run(container, command)

    def count_rows(self, container: Container, table_name: str) -> CommandResult:
        quoted_table = _quoted_table_name(table_name)
        command = [
            "psql",
            "--no-psqlrc",
            "--quiet",
            "--tuples-only",
            "--no-align",
            "--username=resq",
            "--dbname=resq",
            "--command",
            f"SELECT COUNT(*) FROM {quoted_table}",
        ]
        return _run(container, command)

    def count_missing_references(
        self, container: Container, relationship: RelationshipRule
    ) -> CommandResult:
        source_table = _quoted_table_name(relationship.table)
        source_column = _quoted_column_name(relationship.column)
        target_table = _quoted_table_name(relationship.references_table)
        target_column = _quoted_column_name(relationship.references_column)
        query = (
            f"SELECT COUNT(*) FROM {source_table} AS source_row "
            f"WHERE source_row.{source_column} IS NOT NULL "
            "AND NOT EXISTS ("
            f"SELECT 1 FROM {target_table} AS target_row "
            f"WHERE target_row.{target_column} = source_row.{source_column}"
            ")"
        )
        command = [
            "psql",
            "--no-psqlrc",
            "--quiet",
            "--tuples-only",
            "--no-align",
            "--username=resq",
            "--dbname=resq",
            "--command",
            query,
        ]
        return _run(container, command)

    def read_record_values(
        self, container: Container, assertion: RecordAssertion
    ) -> CommandResult:
        table = _quoted_table_name(assertion.table)
        key_conditions = []
        for column, value in assertion.key.items():
            quoted_column = _quoted_column_name(column)
            if value is None:
                key_conditions.append(f"record_row.{quoted_column} IS NULL")
            else:
                key_conditions.append(
                    f"to_jsonb(record_row.{quoted_column}) "
                    f"IS NOT DISTINCT FROM {_jsonb_literal(value)}"
                )

        value_columns = ", ".join(
            f"to_jsonb(record_row.{_quoted_column_name(column)})"
            for column in assertion.values
        )
        query = (
            "SELECT jsonb_build_object("
            "'matches', COUNT(*), "
            "'rows', COALESCE("
            f"jsonb_agg(jsonb_build_array({value_columns})), '[]'::jsonb"
            "))::text "
            f"FROM {table} AS record_row WHERE {' AND '.join(key_conditions)}"
        )
        command = [
            "psql",
            "--no-psqlrc",
            "--quiet",
            "--tuples-only",
            "--no-align",
            "--username=resq",
            "--dbname=resq",
            "--command",
            query,
        ]
        return _run(container, command)
