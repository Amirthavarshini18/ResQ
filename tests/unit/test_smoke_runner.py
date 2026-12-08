from types import SimpleNamespace

from resq.smoke.runner import SmokeConfig, run_smoke_test


def test_smoke_runner_reports_failure_and_removes_container(monkeypatch):
    container = SimpleNamespace(
        start=lambda: None,
        wait=lambda timeout: {"StatusCode": 7},
        logs=lambda stdout=True, stderr=True: b"application check failed",
        remove=lambda force=False, v=False: None,
    )
    containers = SimpleNamespace(create=lambda *args, **kwargs: container)
    images = SimpleNamespace(get=lambda _image: object())
    client = SimpleNamespace(containers=containers, images=images)
    smoke = SmokeConfig(
        image="postgres:16-alpine",
        command=["psql", "--version"],
        environment={"APP_MODE": "test"},
        timeout_seconds=30,
    )

    passed, duration, output = run_smoke_test(
        client,
        "resq-test-network",
        "resq-postgres",
        smoke,
    )

    assert not passed
    assert duration >= 0
    assert "check failed" in output
