import json
import uuid
from datetime import datetime, timezone
from time import monotonic

import docker

from resq.config import ValidationConfig
from resq.databases.postgres import PostgresAdapter
from resq.engine.lifecycle import ensure_image, start_database, wait_until_ready
from resq.models import CheckResult, ValidationReport
from resq.engine.lifecycle import create_network
from resq.reporting.baseline import load_baseline
from resq.smoke.runner import load_smoke_config, run_smoke_test


def _short_message(message: str) -> str:
    limit = 4000
    if len(message) <= limit:
        return message
    return f"{message[:limit]}... (output shortened)"


def _add_failure(report: ValidationReport, name: str, error: Exception | str) -> None:
    report.checks.append(
        CheckResult(name=name, passed=False, message=_short_message(str(error)))
    )


def _json_values_match(expected: object, actual: object) -> bool:
    if isinstance(expected, bool) or isinstance(actual, bool):
        return type(expected) is bool and type(actual) is bool and expected == actual
    if isinstance(expected, (int, float)) and isinstance(actual, (int, float)):
        return expected == actual
    if isinstance(expected, dict) and isinstance(actual, dict):
        return expected.keys() == actual.keys() and all(
            _json_values_match(expected[key], actual[key]) for key in expected
        )
    if isinstance(expected, list) and isinstance(actual, list):
        return len(expected) == len(actual) and all(
            _json_values_match(left, right) for left, right in zip(expected, actual)
        )
    return type(expected) is type(actual) and expected == actual


def run_validation(config: ValidationConfig) -> ValidationReport:
    baseline = load_baseline(config.baseline)
    smoke = load_smoke_config(config.smoke_config) if config.smoke_config else None
    report = ValidationReport(
        backup=config.backup,
        passed=False,
        started_at=datetime.now(timezone.utc).isoformat(),
    )
    container = None
    client = None
    network = None
    adapter = PostgresAdapter()

    report.checks.append(
        CheckResult(
            name="Baseline",
            passed=True,
            message=(
                f"Loaded {len(baseline.table_counts)} table-count check(s), "
                f"{len(baseline.relationships)} relationship check(s), and "
                f"{len(baseline.records)} record check(s)."
            ),
        )
    )
    try:
        client = docker.from_env(timeout=600)
        client.ping()
        report.checks.append(
            CheckResult(name="Docker", passed=True, message="Docker Engine is available.")
        )
        ensure_image(client, config.postgres_image)
        report.checks.append(
            CheckResult(
                name="PostgreSQL image",
                passed=True,
                message=f"Using {config.postgres_image}.",
            )
        )
        if smoke is not None:
            network = create_network(client, f"resq-{uuid.uuid4().hex[:12]}")
            container, backup_path = start_database(
                client,
                config.postgres_image,
                config.backup,
                network_name=network.name,
            )
        else:
            container, backup_path = start_database(
                client,
                config.postgres_image,
                config.backup,
            )
        wait_until_ready(container)
        report.checks.append(
            CheckResult(
                name="Isolation",
                passed=True,
                message="Temporary database has no network and the backup is mounted read-only.",
            )
        )

        restore_started = monotonic()
        restore_result = adapter.restore(container, backup_path, config.backup.suffix)
        report.restore_duration_seconds = monotonic() - restore_started
        restore_message = (
            "Backup restored successfully."
            if restore_result.exit_code == 0
            else _short_message(restore_result.output)
            or f"Restore command exited with code {restore_result.exit_code}."
        )
        report.checks.append(
            CheckResult(
                name="Restore",
                passed=restore_result.exit_code == 0,
                message=restore_message,
            )
        )
        if restore_result.exit_code != 0:
            return report

        for table_name, expected_count in baseline.table_counts.items():
            count_result = adapter.count_rows(container, table_name)
            if count_result.exit_code != 0:
                report.checks.append(
                    CheckResult(
                        name=f"Table: {table_name}",
                        passed=False,
                        message=_short_message(count_result.output)
                        or f"Could not read table (exit code {count_result.exit_code}).",
                        expected=expected_count,
                    )
                )
                continue
            try:
                actual_count = int(count_result.output)
            except ValueError:
                report.checks.append(
                    CheckResult(
                        name=f"Table: {table_name}",
                        passed=False,
                        message=f"Could not read a row count: {count_result.output!r}",
                        expected=expected_count,
                    )
                )
                continue
            report.checks.append(
                CheckResult(
                    name=f"Table: {table_name}",
                    passed=actual_count == expected_count,
                    message=(
                        "Row count matches."
                        if actual_count == expected_count
                        else "Row count does not match."
                    ),
                    expected=expected_count,
                    actual=actual_count,
                )
            )

        for relationship in baseline.relationships:
            name = (
                f"Relationship: {relationship.table}.{relationship.column} -> "
                f"{relationship.references_table}.{relationship.references_column}"
            )
            result = adapter.count_missing_references(container, relationship)
            if result.exit_code != 0:
                report.checks.append(
                    CheckResult(
                        name=name,
                        passed=False,
                        message=_short_message(result.output)
                        or f"Could not check relationship (exit code {result.exit_code}).",
                        expected=0,
                    )
                )
                continue
            try:
                missing_count = int(result.output)
            except ValueError:
                report.checks.append(
                    CheckResult(
                        name=name,
                        passed=False,
                        message=f"Could not read a missing-reference count: {result.output!r}",
                        expected=0,
                    )
                )
                continue
            report.checks.append(
                CheckResult(
                    name=name,
                    passed=missing_count == 0,
                    message=(
                        "All references point to existing records."
                        if missing_count == 0
                        else f"{missing_count} row(s) reference missing records."
                    ),
                    expected=0,
                    actual=missing_count,
                )
            )

        for assertion in baseline.records:
            key_text = ", ".join(
                f"{column}={value!r}" for column, value in assertion.key.items()
            )
            name = f"Record: {assertion.table} where {key_text}"
            result = adapter.read_record_values(container, assertion)
            if result.exit_code != 0:
                report.checks.append(
                    CheckResult(
                        name=name,
                        passed=False,
                        message=_short_message(result.output)
                        or f"Could not read record values (exit code {result.exit_code}).",
                        expected=assertion.values,
                    )
                )
                continue
            try:
                actual_result = json.loads(result.output)
                if not isinstance(actual_result, dict):
                    raise ValueError("Unexpected record query result.")
                matches = actual_result["matches"]
                rows = actual_result["rows"]
                if (
                    isinstance(matches, bool)
                    or not isinstance(matches, int)
                    or not isinstance(rows, list)
                    or any(not isinstance(row, list) for row in rows)
                ):
                    raise ValueError("Unexpected record query result.")
            except (json.JSONDecodeError, KeyError, TypeError, ValueError) as exc:
                report.checks.append(
                    CheckResult(
                        name=name,
                        passed=False,
                        message=f"Could not read actual record values: {exc}",
                        expected=assertion.values,
                    )
                )
                continue

            if matches != 1:
                report.checks.append(
                    CheckResult(
                        name=name,
                        passed=False,
                        message=f"Expected one matching record, found {matches}.",
                        expected=assertion.values,
                        actual={"matches": matches, "rows": rows},
                    )
                )
                continue
            if len(rows) != 1 or len(rows[0]) != len(assertion.values):
                report.checks.append(
                    CheckResult(
                        name=name,
                        passed=False,
                        message="Could not read the expected fields from the matching record.",
                        expected=assertion.values,
                        actual={"matches": matches, "rows": rows},
                    )
                )
                continue

            actual_values = dict(zip(assertion.values, rows[0], strict=True))
            values_match = _json_values_match(assertion.values, actual_values)
            report.checks.append(
                CheckResult(
                    name=name,
                    passed=values_match,
                    message=(
                        "Expected values match the restored record."
                        if values_match
                        else "Expected values do not match the restored record."
                    ),
                    expected=assertion.values,
                    actual=actual_values,
                )
            )

        if smoke is not None:
            smoke_passed, smoke_duration, smoke_output = run_smoke_test(
                client,
                network.name,
                container.name,
                smoke,
            )
            report.smoke_duration_seconds = smoke_duration
            report.checks.append(
                CheckResult(
                    name="Application smoke test",
                    passed=smoke_passed,
                    message=_short_message(smoke_output),
                )
            )
    except docker.errors.DockerException as exc:
        _add_failure(report, "Docker", exc)
    except (OSError, RuntimeError, TimeoutError, ValueError) as exc:
        _add_failure(report, "Validation", exc)
    finally:
        if container is not None:
            try:
                container.remove(force=True, v=True)
                report.checks.append(
                    CheckResult(
                        name="Cleanup",
                        passed=True,
                        message="Temporary database and its storage were removed.",
                    )
                )
            except docker.errors.DockerException as exc:
                report.cleanup_complete = False
                _add_failure(report, "Cleanup", exc)
        if network is not None:
            try:
                network.remove()
            except docker.errors.DockerException as exc:
                report.cleanup_complete = False
                _add_failure(report, "Cleanup", exc)
        if client is not None:
            client.close()
        report.passed = report.cleanup_complete and bool(report.checks) and all(
            check.passed for check in report.checks
        )
    return report
