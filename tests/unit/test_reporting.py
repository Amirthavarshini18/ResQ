import json

import pytest

from resq.models import CheckResult, ValidationReport
from resq.reporting import file_writer
from resq.reporting.json_report import write_json_report
from resq.reporting.markdown_report import write_markdown_report


def _report(tmp_path):
    return ValidationReport(
        backup=tmp_path / "backup.sql",
        passed=False,
        checks=[
            CheckResult(
                name="Table: customers",
                passed=False,
                message="Row count does not match.",
                expected=5,
                actual=4,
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
