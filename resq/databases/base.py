from dataclasses import dataclass
from typing import Protocol

from docker.models.containers import Container

from resq.models import RecordAssertion, RelationshipRule


@dataclass(frozen=True)
class CommandResult:
    exit_code: int
    output: str


class DatabaseAdapter(Protocol):
    def restore(self, container: Container, backup_path: str, suffix: str) -> CommandResult: ...

    def count_rows(self, container: Container, table_name: str) -> CommandResult: ...

    def count_missing_references(
        self, container: Container, relationship: RelationshipRule
    ) -> CommandResult: ...

    def read_record_values(
        self, container: Container, assertion: RecordAssertion
    ) -> CommandResult: ...
