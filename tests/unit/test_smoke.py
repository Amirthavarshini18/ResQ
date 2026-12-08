import pytest

from resq.models import SmokeTestError
from resq.smoke.runner import load_smoke_config


def test_load_smoke_config(tmp_path):
    path = tmp_path / "smoke.yaml"
    path.write_text(
        "image: postgres:16-alpine\n"
        "command: [psql, --no-psqlrc, --version]\n"
        "environment:\n"
        "  APP_MODE: test\n"
        "timeout_seconds: 30\n",
        encoding="utf-8",
    )

    smoke = load_smoke_config(path)

    assert smoke.image == "postgres:16-alpine"
    assert smoke.command == ["psql", "--no-psqlrc", "--version"]
    assert smoke.environment == {"APP_MODE": "test"}
    assert smoke.timeout_seconds == 30


@pytest.mark.parametrize(
    "content",
    [
        "{}",
        "image: postgres:16-alpine\ncommand: []\n",
        "image: postgres:16-alpine\ncommand: [psql]\ntimeout_seconds: 0\n",
        "image: postgres:16-alpine\ncommand: [psql]\nenvironment: invalid\n",
    ],
)
def test_rejects_invalid_smoke_config(tmp_path, content):
    path = tmp_path / "smoke.yaml"
    path.write_text(content, encoding="utf-8")

    with pytest.raises(SmokeTestError):
        load_smoke_config(path)


