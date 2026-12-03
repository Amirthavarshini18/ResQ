from dataclasses import dataclass
from typing import Protocol

from docker.models.containers import Container


@dataclass(frozen=True)
class CommandResult:
    exit_code: int
    output: str


class DatabaseAdapter(Protocol):
    def restore(self, container: Container, backup_path: str, suffix: str) -> CommandResult: ...

    def count_rows(self, container: Container, table_name: str) -> CommandResult: ...
