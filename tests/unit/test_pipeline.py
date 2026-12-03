from unittest.mock import MagicMock

from docker.models.containers import ExecResult

from resq.config import ValidationConfig
from resq.engine import pipeline


def _run_fake_validation(tmp_path, monkeypatch, expected_count, actual_count):
    backup = tmp_path / "backup.sql"
    baseline = tmp_path / "baseline.json"
    backup.touch()
    baseline.write_text(
        f'{{"tables": {{"customers": {expected_count}}}}}',
        encoding="utf-8",
    )

    container = MagicMock()
    container.exec_run.side_effect = [
        ExecResult(0, (b"Backup restored.", b"")),
        ExecResult(0, (str(actual_count).encode(), b"")),
    ]
    client = MagicMock()
    monkeypatch.setattr(pipeline.docker, "from_env", MagicMock(return_value=client))
    monkeypatch.setattr(pipeline, "ensure_image", MagicMock())
    monkeypatch.setattr(
        pipeline,
        "start_database",
        MagicMock(return_value=(container, "/resq-input/backup.sql")),
    )
    monkeypatch.setattr(pipeline, "wait_until_ready", MagicMock())

    report = pipeline.run_validation(
        ValidationConfig(backup, baseline, tmp_path / "reports", "postgres", "postgres:16-alpine")
    )
    return report, container, client


def test_validation_passes_and_removes_container(tmp_path, monkeypatch):
    report, container, client = _run_fake_validation(tmp_path, monkeypatch, 2, 2)

    assert report.passed
    container.remove.assert_called_once_with(force=True, v=True)
    client.close.assert_called_once()
    assert report.restore_duration_seconds is not None


def test_row_count_mismatch_fails_validation_and_removes_container(tmp_path, monkeypatch):
    report, container, client = _run_fake_validation(tmp_path, monkeypatch, 3, 2)

    assert not report.passed
    container.remove.assert_called_once_with(force=True, v=True)
    client.close.assert_called_once()
