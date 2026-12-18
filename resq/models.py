from dataclasses import dataclass, field
from pathlib import Path
from typing import Any


class ResQError(Exception):
    """Base exception for ResQ errors."""


class ConfigurationError(ResQError):
    """Raised when command or configuration values are invalid."""


class BaselineError(ResQError):
    """Raised when the baseline file is invalid."""


class SmokeTestError(ResQError):
    """Raised when the application smoke-test configuration is invalid."""


@dataclass(frozen=True)
class CheckResult:
    name: str
    passed: bool
    message: str
    expected: Any | None = None
    actual: Any | None = None


@dataclass(frozen=True)
class RelationshipRule:
    table: str
    column: str
    references_table: str
    references_column: str


@dataclass(frozen=True)
class RecordAssertion:
    table: str
    key: dict[str, Any]
    values: dict[str, Any]


@dataclass(frozen=True)
class Baseline:
    table_counts: dict[str, int]
    relationships: tuple[RelationshipRule, ...] = ()
    records: tuple[RecordAssertion, ...] = ()


@dataclass
class ValidationReport:
    backup: Path
    passed: bool
    restore_duration_seconds: float | None = None
    checks: list[CheckResult] = field(default_factory=list)
    cleanup_complete: bool = True
    started_at: str = ""
    smoke_duration_seconds: float | None = None
