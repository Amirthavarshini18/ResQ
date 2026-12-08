import pytest

from resq.config import resolve_validation_config
from resq.models import ConfigurationError


def test_resolve_config_uses_paths_relative_to_config_file(tmp_path):
    backup = tmp_path / "backup.dump"
    baseline = tmp_path / "baseline.json"
    backup.touch()
    baseline.write_text('{"tables": {}}', encoding="utf-8")
    config = tmp_path / "resq.yaml"
    config.write_text(
        "backup: backup.dump\nbaseline: baseline.json\noutput: reports\n",
        encoding="utf-8",
    )

    resolved = resolve_validation_config(
        backup=None,
        baseline=None,
        output=None,
        database=None,
        config_path=config,
    )

    assert resolved.backup == backup
    assert resolved.baseline == baseline
    assert resolved.output == tmp_path / "reports"
    assert resolved.database == "postgres"


def test_cli_values_override_config_paths(tmp_path):
    configured_backup = tmp_path / "configured.dump"
    selected_backup = tmp_path / "selected.dump"
    baseline = tmp_path / "baseline.json"
    configured_backup.touch()
    selected_backup.touch()
    baseline.touch()
    config = tmp_path / "resq.yaml"
    config.write_text(
        "backup: configured.dump\nbaseline: baseline.json\n",
        encoding="utf-8",
    )

    resolved = resolve_validation_config(
        backup=selected_backup,
        baseline=None,
        output=None,
        database=None,
        config_path=config,
    )

    assert resolved.backup == selected_backup


def test_missing_backup_is_rejected(tmp_path):
    baseline = tmp_path / "baseline.json"
    baseline.touch()

    with pytest.raises(ConfigurationError, match="Backup file does not exist"):
        resolve_validation_config(
            backup=tmp_path / "missing.dump",
            baseline=baseline,
            output=None,
            database=None,
            config_path=None,
        )


def test_unknown_config_setting_is_rejected(tmp_path):
    config = tmp_path / "resq.yaml"
    config.write_text("unexpected: true\n", encoding="utf-8")

    with pytest.raises(ConfigurationError, match="Unknown configuration setting"):
        resolve_validation_config(
            backup=None,
            baseline=None,
            output=None,
            database=None,
            config_path=config,
        )


def test_config_resolves_smoke_file_relative_to_config(tmp_path):
    backup = tmp_path / "backup.sql"
    baseline = tmp_path / "baseline.json"
    smoke = tmp_path / "smoke.yaml"
    backup.touch()
    baseline.touch()
    smoke.write_text("image: postgres:16-alpine\ncommand: [psql, --version]\n")
    config = tmp_path / "resq.yaml"
    config.write_text(
        "backup: backup.sql\nbaseline: baseline.json\nsmoke: smoke.yaml\n",
        encoding="utf-8",
    )

    resolved = resolve_validation_config(
        backup=None,
        baseline=None,
        output=None,
        database=None,
        config_path=config,
    )

    assert resolved.smoke_config == smoke
