import json

import pytest

from resq.models import BaselineError, RecordAssertion, RelationshipRule
from resq.reporting.baseline import load_baseline


def test_loads_baseline_table_counts(tmp_path):
    baseline = tmp_path / "baseline.json"
    baseline.write_text(
        '{"tables": {"customers": 2, "public.orders": 5}}',
        encoding="utf-8",
    )

    loaded = load_baseline(baseline)
    assert loaded.table_counts == {"customers": 2, "public.orders": 5}
    assert loaded.relationships == ()
    assert loaded.records == ()


def test_loads_relationship_checks(tmp_path):
    baseline = tmp_path / "baseline.json"
    baseline.write_text(
        json.dumps(
            {
                "tables": {"orders": 3},
                "relationships": [
                    {
                        "table": "orders",
                        "column": "customer_id",
                        "references_table": "customers",
                        "references_column": "id",
                    }
                ],
            }
        ),
        encoding="utf-8",
    )

    loaded = load_baseline(baseline)

    assert loaded.relationships == (
        RelationshipRule(
            table="orders",
            column="customer_id",
            references_table="customers",
            references_column="id",
        ),
    )


def test_loads_expected_record_values(tmp_path):
    baseline = tmp_path / "baseline.json"
    baseline.write_text(
        json.dumps(
            {
                "tables": {"customers": 2},
                "records": [
                    {
                        "table": "customers",
                        "key": {"id": 1},
                        "values": {"name": "Avery"},
                    }
                ],
            }
        ),
        encoding="utf-8",
    )

    loaded = load_baseline(baseline)

    assert loaded.records == (
        RecordAssertion(
            table="customers",
            key={"id": 1},
            values={"name": "Avery"},
        ),
    )


@pytest.mark.parametrize(
    "content",
    [
        '{"tables": []}',
        '{"tables": {}}',
        '{"tables": {"orders; DROP TABLE users": 1}}',
        '{"tables": {"orders": -1}}',
        '{"tables": {"orders": true}}',
        '{"tables": {"orders": 1}, "relationships": {}}',
        (
            '{"tables": {"orders": 1}, "relationships": [{"table": "orders", '
            '"column": "customer_id; DROP TABLE users", "references_table": "customers", '
            '"references_column": "id"}]}'
        ),
        (
            '{"tables": {"orders": 1}, "relationships": [{"table": "orders", '
            '"column": "customer_id", "references_table": "customers"}]}'
        ),
        '{"tables": {"customers": 1}, "records": {}}',
        (
            '{"tables": {"customers": 1}, "records": [{"table": "customers", '
            '"key": {}, "values": {"name": "Avery"}}]}'
        ),
        (
            '{"tables": {"customers": 1}, "records": [{"table": "customers", '
            '"key": {"id": 1}, "values": {"name; DROP TABLE customers": "Avery"}}]}'
        ),
        (
            '{"tables": {"customers": 1}, "records": [{"table": "customers", '
            '"key": {"id": 1}, "values": {"name": NaN}}]}'
        ),
    ],
)
def test_rejects_invalid_baseline(tmp_path, content):
    baseline = tmp_path / "baseline.json"
    baseline.write_text(content, encoding="utf-8")

    with pytest.raises(BaselineError):
        load_baseline(baseline)
