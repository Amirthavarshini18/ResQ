import json
from types import SimpleNamespace

import pytest

from resq import cli
from resq.models import (
    BaselineError,
    CheckResult,
    ConfigurationError,
    SmokeTestError,
    ValidationReport,
)
from resq.reporting import file_writer
from resq.reporting.json_report import write_json_report
from resq.reporting.markdown_report import write_markdown_report


def _report(tmp_path, passed=False):
    return ValidationReport(
        backup=tmp_path / "backup.sql",
        passed=passed,
        checks=[
            CheckResult(
                name="Table: customers",
                passed=passed,
                message="Row count matches." if passed else "Row count does not match.",
                expected=5,
                actual=5 if passed else 4,
            )
        ],
        started_at="2026-12-11T00:00:00+00:00",
    )


def test_writes_json_report_with_validation_details(tmp_path):
    report_path = write_json_report(_report(tmp_path), tmp_path / "reports")

    data = json.loads(report_path.read_text(encoding="utf-8"))
    assert data["passed"] is False
    assert data["checks"][0]["expected"] == 5
    assert data["checks"][0]["actual"] == 4
    assert data["schema_version"] == 1


def test_writes_markdown_report_with_validation_details(tmp_path):
    report_path = write_markdown_report(_report(tmp_path), tmp_path / "reports")

    content = report_path.read_text(encoding="utf-8")
    assert "**Result:** FAIL" in content
    assert "Row count does not match." in content
    assert "| 5 | 4 |" in content


def test_writes_passing_json_and_markdown_reports(tmp_path):
    report = _report(tmp_path, passed=True)
    json_path = write_json_report(report, tmp_path / "reports")
    markdown_path = write_markdown_report(report, tmp_path / "reports")

    data = json.loads(json_path.read_text(encoding="utf-8"))
    content = markdown_path.read_text(encoding="utf-8")
    assert data["passed"] is True
    assert data["checks"][0]["passed"] is True
    assert "**Result:** PASS" in content
    assert "Row count matches." in content


@pytest.mark.parametrize(
    ("passed", "expected_exit_code", "expected_result"),
    [(True, 0, "PASS"), (False, 1, "FAIL")],
)
def test_cli_exit_code_matches_validation_result(
    tmp_path, monkeypatch, capsys, passed, expected_exit_code, expected_result
):
    config = SimpleNamespace(output=tmp_path / "reports")
    report = _report(tmp_path, passed=passed)
    monkeypatch.setattr(cli, "resolve_validation_config", lambda **kwargs: config)
    monkeypatch.setattr(cli, "run_validation", lambda config: report)
    monkeypatch.setattr(cli, "write_json_report", lambda report, output: output / "report.json")
    monkeypatch.setattr(
        cli,
        "write_markdown_report",
        lambda report, output: output / "report.md",
    )

    exit_code = cli.main(["validate"])

    assert exit_code == expected_exit_code
    assert f"Result: {expected_result}" in capsys.readouterr().out


@pytest.mark.parametrize(
    ("failure_stage", "error_type"),
    [
        ("configuration", ConfigurationError),
        ("validation", BaselineError),
        ("validation", SmokeTestError),
        ("report", OSError),
    ],
)
def test_cli_returns_error_exit_code_for_errors(
    tmp_path, monkeypatch, capsys, failure_stage, error_type
):
    config = SimpleNamespace(output=tmp_path / "reports")
    report = _report(tmp_path, passed=True)

    def raise_error(*args, **kwargs):
        raise error_type("expected failure")

    monkeypatch.setattr(
        cli,
        "resolve_validation_config",
        raise_error if failure_stage == "configuration" else lambda **kwargs: config,
    )
    monkeypatch.setattr(
        cli,
        "run_validation",
        raise_error if failure_stage == "validation" else lambda config: report,
    )
    monkeypatch.setattr(
        cli,
        "write_json_report",
        raise_error
        if failure_stage == "report"
        else lambda report, output: output / "report.json",
    )

    assert cli.main(["validate"]) == 2
    assert "resq: error: expected failure" in capsys.readouterr().err


def test_atomic_writer_replaces_destination_only_after_write_succeeds(tmp_path):
    target = tmp_path / "report.json"
    target.write_text("previous report", encoding="utf-8")

    def fail_replace(source, destination):
        assert source.parent == target.parent
        assert destination == target
        raise OSError("replace failed")

    with pytest.MonkeyPatch.context() as monkeypatch:
        monkeypatch.setattr(file_writer.os, "replace", fail_replace)
        with pytest.raises(OSError, match="replace failed"):
            file_writer.write_atomic_text(target, "new report")

    assert target.read_text(encoding="utf-8") == "previous report"
    assert list(tmp_path.iterdir()) == [target]
