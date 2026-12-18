import json
from pathlib import Path

import pytest

from resq.cli import main
from resq.engine.lifecycle import start_database, wait_until_ready

pytestmark = pytest.mark.integration

_ROOT = Path(__file__).resolve().parents[2]
_DEMO_BACKUP = _ROOT / "examples" / "demo_backup.sql"


def _write_baseline(
    path: Path,
    tables: dict[str, int],
    relationships: list[dict[str, str]] | None = None,
    records: list[dict[str, object]] | None = None,
) -> Path:
    content: dict[str, object] = {"tables": tables}
    if relationships is not None:
        content["relationships"] = relationships
    if records is not None:
        content["records"] = records
    path.write_text(json.dumps(content), encoding="utf-8")
    return path


def _run_validation(
    backup: Path,
    baseline: Path,
    output: Path,
    capsys,
    smoke: Path | None = None,
) -> tuple[int, str]:
    arguments = [
        "validate",
        "--backup",
        str(backup),
        "--baseline",
        str(baseline),
        "--output",
        str(output),
    ]
    if smoke is not None:
        arguments.extend(["--smoke", str(smoke)])
    exit_code = main(arguments)
    return exit_code, capsys.readouterr().out


def _load_json_report(output: Path) -> dict:
    reports = list(output.glob("*.json"))
    assert len(reports) == 1
    return json.loads(reports[0].read_text(encoding="utf-8"))


def _assert_no_new_containers(managed_container_ids, before: set[str]) -> None:
    assert managed_container_ids() == before


def test_restores_sql_backup_checks_counts_and_cleans_up(
    tmp_path, capsys, managed_container_ids
):
    baseline = _write_baseline(
        tmp_path / "baseline.json",
        {"customers": 2, "orders": 3},
        [
            {
                "table": "orders",
                "column": "customer_id",
                "references_table": "customers",
                "references_column": "id",
            }
        ],
        [
            {
                "table": "customers",
                "key": {"id": 1},
                "values": {"name": "Avery"},
            }
        ],
    )
    output = tmp_path / "reports"
    before = managed_container_ids()

    exit_code, terminal_output = _run_validation(_DEMO_BACKUP, baseline, output, capsys)
    report = _load_json_report(output)

    assert exit_code == 0
    assert "Result: PASS" in terminal_output
    assert report["passed"] is True
    assert report["cleanup_complete"] is True
    counts = {
        check["name"]: check["actual"]
        for check in report["checks"]
        if check["name"].startswith("Table: ")
    }
    assert counts == {"Table: customers": 2, "Table: orders": 3}
    assert any(
        check["name"] == "Relationship: orders.customer_id -> customers.id"
        and check["passed"] is True
        and check["expected"] == 0
        and check["actual"] == 0
        for check in report["checks"]
    )
    assert any(
        check["name"] == "Record: customers where id=1"
        and check["passed"] is True
        and check["expected"] == {"name": "Avery"}
        and check["actual"] == {"name": "Avery"}
        for check in report["checks"]
    )
    assert len(list(output.glob("*.md"))) == 1
    _assert_no_new_containers(managed_container_ids, before)


def test_wrong_record_value_fails_and_reports_actual_value(
    tmp_path, capsys, managed_container_ids
):
    baseline = _write_baseline(
        tmp_path / "baseline.json",
        {"customers": 2},
        records=[
            {
                "table": "customers",
                "key": {"id": 1},
                "values": {"name": "Wrong name"},
            },
            {
                "table": "customers",
                "key": {"id": 99},
                "values": {"name": "Missing customer"},
            },
        ],
    )
    output = tmp_path / "reports"
    before = managed_container_ids()

    exit_code, _ = _run_validation(_DEMO_BACKUP, baseline, output, capsys)
    report = _load_json_report(output)

    assert exit_code == 1
    assert report["passed"] is False
    assert any(
        check["name"] == "Record: customers where id=1"
        and check["passed"] is False
        and check["expected"] == {"name": "Wrong name"}
        and check["actual"] == {"name": "Avery"}
        for check in report["checks"]
    )
    assert any(
        check["name"] == "Record: customers where id=99"
        and check["passed"] is False
        and check["expected"] == {"name": "Missing customer"}
        and check["actual"] == {"matches": 0, "rows": []}
        for check in report["checks"]
    )
    _assert_no_new_containers(managed_container_ids, before)


def test_missing_relationship_target_fails_and_cleans_up(
    tmp_path, capsys, managed_container_ids
):
    backup = tmp_path / "orphan.sql"
    backup.write_text(
        "CREATE TABLE customers (id integer PRIMARY KEY); "
        "CREATE TABLE orders (id integer PRIMARY KEY, customer_id integer); "
        "INSERT INTO customers VALUES (1); "
        "INSERT INTO orders VALUES (1, 1), (2, 99), (3, NULL);",
        encoding="utf-8",
    )
    baseline = _write_baseline(
        tmp_path / "baseline.json",
        {"customers": 1, "orders": 3},
        [
            {
                "table": "orders",
                "column": "customer_id",
                "references_table": "customers",
                "references_column": "id",
            }
        ],
    )
    output = tmp_path / "reports"
    before = managed_container_ids()

    exit_code, _ = _run_validation(backup, baseline, output, capsys)
    report = _load_json_report(output)

    assert exit_code == 1
    assert report["passed"] is False
    assert report["cleanup_complete"] is True
    assert any(
        check["name"] == "Relationship: orders.customer_id -> customers.id"
        and check["passed"] is False
        and check["expected"] == 0
        and check["actual"] == 1
        for check in report["checks"]
    )
    _assert_no_new_containers(managed_container_ids, before)


@pytest.fixture
def custom_format_backup(tmp_path, docker_client):
    backup = tmp_path / "demo.dump"
    backup.touch()
    container, _ = start_database(docker_client, "postgres:16-alpine", backup)
    try:
        wait_until_ready(container)
        seed_result = container.exec_run(
            [
                "psql",
                "--no-psqlrc",
                "--set",
                "ON_ERROR_STOP=1",
                "--username=resq",
                "--dbname=resq",
                "--command",
                "CREATE TABLE demo (id integer PRIMARY KEY); "
                "INSERT INTO demo (id) VALUES (1), (2), (3);",
            ],
            user="postgres",
        )
        assert seed_result.exit_code == 0

        dump_result = container.exec_run(
            ["pg_dump", "--format=custom", "--username=resq", "--dbname=resq"],
            user="postgres",
            demux=True,
        )
        assert dump_result.exit_code == 0
        stdout, stderr = dump_result.output
        assert stdout
        assert not stderr
        backup.write_bytes(stdout)
    finally:
        container.remove(force=True, v=True)
    return backup


def test_restores_custom_format_dump_and_cleans_up(
    tmp_path, capsys, managed_container_ids, custom_format_backup
):
    baseline = _write_baseline(tmp_path / "baseline.json", {"demo": 3})
    output = tmp_path / "reports"
    before = managed_container_ids()

    exit_code, _ = _run_validation(custom_format_backup, baseline, output, capsys)
    report = _load_json_report(output)

    assert exit_code == 0
    assert report["passed"] is True
    assert report["cleanup_complete"] is True
    assert any(
        check["name"] == "Table: demo"
        and check["expected"] == 3
        and check["actual"] == 3
        for check in report["checks"]
    )
    _assert_no_new_containers(managed_container_ids, before)


@pytest.mark.parametrize(
    ("backup_content", "baseline_tables", "expected_failed_check"),
    [
        ("CREATE TABLE broken (id integer); THIS IS NOT SQL;", {"broken": 0}, "Restore"),
        (_DEMO_BACKUP, {"missing_table": 0}, "Table: missing_table"),
    ],
)
def test_failed_validation_reports_error_and_cleans_up(
    tmp_path,
    capsys,
    managed_container_ids,
    backup_content,
    baseline_tables,
    expected_failed_check,
):
    backup = tmp_path / "bad.sql"
    if isinstance(backup_content, Path):
        backup.write_bytes(backup_content.read_bytes())
    else:
        backup.write_text(backup_content, encoding="utf-8")
    baseline = _write_baseline(tmp_path / "baseline.json", baseline_tables)
    output = tmp_path / "reports"
    before = managed_container_ids()

    exit_code, terminal_output = _run_validation(backup, baseline, output, capsys)
    report = _load_json_report(output)

    assert exit_code == 1
    assert "Result: FAIL" in terminal_output
    assert report["passed"] is False
    assert report["cleanup_complete"] is True
    assert any(
        check["name"] == expected_failed_check and check["passed"] is False
        for check in report["checks"]
    )
    _assert_no_new_containers(managed_container_ids, before)


def test_row_count_mismatch_fails_and_cleans_up(tmp_path, capsys, managed_container_ids):
    baseline = _write_baseline(tmp_path / "baseline.json", {"customers": 99})
    output = tmp_path / "reports"
    before = managed_container_ids()

    exit_code, _ = _run_validation(_DEMO_BACKUP, baseline, output, capsys)
    report = _load_json_report(output)

    assert exit_code == 1
    assert report["passed"] is False
    assert report["cleanup_complete"] is True
    assert any(
        check["name"] == "Table: customers"
        and check["expected"] == 99
        and check["actual"] == 2
        and check["passed"] is False
        for check in report["checks"]
    )
    _assert_no_new_containers(managed_container_ids, before)


def test_application_smoke_test_runs_against_restored_database(
    tmp_path, capsys, managed_container_ids
):
    baseline = _write_baseline(tmp_path / "baseline.json", {"customers": 2, "orders": 3})
    smoke = tmp_path / "smoke.yaml"
    smoke.write_text(
        "image: postgres:16-alpine\n"
        "command:\n"
        "  - psql\n"
        "  - --no-psqlrc\n"
        "  - --tuples-only\n"
        "  - --no-align\n"
        "  - --command\n"
        "  - SELECT COUNT(*) FROM public.customers;\n"
        "timeout_seconds: 30\n",
        encoding="utf-8",
    )
    output = tmp_path / "reports"
    before = managed_container_ids()

    exit_code, terminal_output = _run_validation(
        _DEMO_BACKUP,
        baseline,
        output,
        capsys,
        smoke,
    )
    report = _load_json_report(output)

    assert exit_code == 0
    assert "Application smoke test" in terminal_output
    assert report["passed"] is True
    smoke_check = next(
        check
        for check in report["checks"]
        if check["name"] == "Application smoke test"
    )
    assert smoke_check["passed"] is True
    assert "2" in smoke_check["message"]
    assert report["smoke_duration_seconds"] is not None
    assert report["cleanup_complete"] is True
    _assert_no_new_containers(managed_container_ids, before)
