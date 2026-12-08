from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml

from resq.models import ConfigurationError


@dataclass(frozen=True)
class ValidationConfig:
    backup: Path
    baseline: Path
    output: Path
    database: str
    postgres_image: str
    smoke_config: Path | None = None


def _read_settings(config_path: Path | None) -> dict[str, Any]:
    if config_path is None:
        return {}

    path = config_path.expanduser().resolve()
    if not path.is_file():
        raise ConfigurationError(f"Configuration file does not exist: {path}")

    try:
        contents = yaml.safe_load(path.read_text(encoding="utf-8"))
    except (OSError, yaml.YAMLError) as exc:
        raise ConfigurationError(f"Could not read configuration file {path}: {exc}") from exc

    if contents is None:
        return {}
    if not isinstance(contents, dict):
        raise ConfigurationError("Configuration file must contain a YAML mapping.")

    supported_keys = {"backup", "baseline", "output", "database", "postgres_image", "smoke"}
    unknown_keys = set(contents) - supported_keys
    if unknown_keys:
        names = ", ".join(sorted(str(key) for key in unknown_keys))
        raise ConfigurationError(f"Unknown configuration setting(s): {names}")

    path_keys = {"backup", "baseline", "output", "smoke"}
    settings: dict[str, Any] = {}
    for key, value in contents.items():
        if key in path_keys:
            if not isinstance(value, str) or not value.strip():
                raise ConfigurationError(f"Configuration setting '{key}' must be a non-empty path.")
            settings[key] = (path.parent / value).expanduser()
        else:
            settings[key] = value
    return settings


def _as_path(value: Any, name: str) -> Path:
    if not isinstance(value, (str, Path)) or not str(value).strip():
        raise ConfigurationError(f"'{name}' must be a non-empty path.")
    return Path(value).expanduser()


def _validate_input_file(value: Any, name: str) -> Path:
    path = _as_path(value, name).resolve()
    if not path.is_file():
        raise ConfigurationError(f"{name.capitalize()} file does not exist: {path}")
    return path


def _validate_output_directory(value: Any) -> Path:
    path = _as_path(value, "output").resolve()
    if path.exists() and not path.is_dir():
        raise ConfigurationError(f"Output path is not a directory: {path}")

    parent = path.parent
    while not parent.exists() and parent != parent.parent:
        parent = parent.parent
    if not parent.is_dir():
        raise ConfigurationError(f"Cannot create output directory under: {parent}")
    return path


def resolve_validation_config(
    *,
    backup: Path | None,
    baseline: Path | None,
    output: Path | None,
    database: str | None,
    config_path: Path | None,
    postgres_image: str | None = None,
    smoke: Path | None = None,
) -> ValidationConfig:
    settings = _read_settings(config_path)
    backup_value = backup if backup is not None else settings.get("backup")
    baseline_value = baseline if baseline is not None else settings.get("baseline")
    output_value = output if output is not None else settings.get("output", "reports")
    database_value = database if database is not None else settings.get("database", "postgres")
    image_value = postgres_image if postgres_image is not None else settings.get(
        "postgres_image", "postgres:16-alpine"
    )
    smoke_value = smoke if smoke is not None else settings.get("smoke")

    if backup_value is None:
        raise ConfigurationError("Provide --backup or set 'backup' in the configuration file.")
    if baseline_value is None:
        raise ConfigurationError("Provide --baseline or set 'baseline' in the configuration file.")
    if database_value != "postgres":
        raise ConfigurationError("The only supported database is 'postgres'.")
    if not isinstance(image_value, str) or not image_value.strip() or any(
        char.isspace() for char in image_value
    ):
        raise ConfigurationError("'postgres_image' must be a non-empty Docker image name.")
    if _as_path(backup_value, "backup").suffix.lower() not in {".dump", ".sql"}:
        raise ConfigurationError("Backup file must end in .dump or .sql.")
    smoke_path = None
    if smoke_value is not None:
        smoke_path = _validate_input_file(smoke_value, "smoke")

    return ValidationConfig(
        backup=_validate_input_file(backup_value, "backup"),
        baseline=_validate_input_file(baseline_value, "baseline"),
        output=_validate_output_directory(output_value),
        database=database_value,
        postgres_image=image_value,
        smoke_config=smoke_path,
    )
