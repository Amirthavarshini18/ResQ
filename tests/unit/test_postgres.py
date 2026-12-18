from unittest.mock import MagicMock

from resq.databases.postgres import PostgresAdapter
from resq.models import RecordAssertion


def test_record_key_value_is_safe_in_sql_query():
    container = MagicMock()
    container.exec_run.return_value.exit_code = 0
    container.exec_run.return_value.output = (b'{"matches": 0, "rows": []}', b"")
    assertion = RecordAssertion(
        table="customers",
        key={"name": "O'Reilly $resq_json$"},
        values={"name": "Avery"},
    )

    PostgresAdapter().read_record_values(container, assertion)

    command = container.exec_run.call_args.args[0]
    query = command[-1]
    assert "$resq_json_$" in query
    assert "O'Reilly $resq_json$" in query
    assert "--set" not in command
