import pytest

from resq.models import BaselineError
from resq.reporting.baseline import load_baseline


def test_loads_baseline_table_counts(tmp_path):
    baseline = tmp_path / "baseline.json"
    baseline.write_text(
        '{"tables": {"customers": 2, "public.orders": 5}}',
        encoding="utf-8",
    )

    assert load_baseline(baseline) == {"customers": 2, "public.orders": 5}


@pytest.mark.parametrize(
    "content",
    [
        '{"tables": []}',
        '{"tables": {}}',
        '{"tables": {"orders; DROP TABLE users": 1}}',
        '{"tables": {"orders": -1}}',
        '{"tables": {"orders": true}}',
    ],
)
def test_rejects_invalid_baseline(tmp_path, content):
    baseline = tmp_path / "baseline.json"
    baseline.write_text(content, encoding="utf-8")

    with pytest.raises(BaselineError):
        load_baseline(baseline)
