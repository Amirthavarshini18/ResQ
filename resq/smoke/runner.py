from dataclasses import dataclass
from pathlib import Path
from time import monotonic
from typing import Any

import docker
import yaml

from resq.models import SmokeTestError


@dataclass(frozen=True)
class SmokeConfig:
    image: str
    command: list[str]
    environment: dict[str, str]
    timeout_seconds: int


def load_smoke_config(path: Path) -> SmokeConfig:
    try:
        content = yaml.safe_load(path.expanduser().resolve().read_text(encoding="utf-8"))
    except (OSError, yaml.YAMLError) as exc:
        raise SmokeTestError(f"Could not read smoke-test YAML {path}: {exc}") from exc

    if not isinstance(content, dict):
        raise SmokeTestError("Smoke-test configuration must be a YAML mapping.")

    image = content.get("image")
    command = content.get("command")
    environment = content.get("environment", {})
    timeout = content.get("timeout_seconds", 60)

    if not isinstance(image, str) or not image.strip():
        raise SmokeTestError("Smoke-test 'image' must be a non-empty Docker image name.")
    if isinstance(command, str):
        if not command.strip():
            raise SmokeTestError("Smoke-test 'command' must not be empty.")
        command_value = [command]
    elif isinstance(command, list) and command and all(isinstance(part, str) for part in command):
        command_value = list(command)
    else:
        raise SmokeTestError("Smoke-test 'command' must be text or a non-empty list of text.")
    if not isinstance(environment, dict) or not all(
        isinstance(key, str) and isinstance(value, str)
        for key, value in environment.items()
    ):
        raise SmokeTestError("Smoke-test 'environment' must map text names to text values.")
    if isinstance(timeout, bool) or not isinstance(timeout, int) or timeout <= 0:
        raise SmokeTestError("Smoke-test 'timeout_seconds' must be a positive whole number.")

    return SmokeConfig(
        image=image.strip(),
        command=command_value,
        environment=dict(environment),
        timeout_seconds=timeout,
    )


def run_smoke_test(
    client: docker.DockerClient,
    network_name: str,
    database_host: str,
    smoke: SmokeConfig,
) -> tuple[bool, float, str]:
    environment = dict(smoke.environment)
    database_url = (
        f"postgresql://resq:resq-validation@{database_host}:5432/resq"
    )
    environment.update(
        {
            "RESQ_DATABASE_HOST": database_host,
            "RESQ_DATABASE_PORT": "5432",
            "RESQ_DATABASE_NAME": "resq",
            "RESQ_DATABASE_USER": "resq",
            "RESQ_DATABASE_PASSWORD": "resq-validation",
            "PGHOST": database_host,
            "PGPORT": "5432",
            "PGDATABASE": "resq",
            "PGUSER": "resq",
            "PGPASSWORD": "resq-validation",
            "DATABASE_URL": database_url,
        }
    )
    command = [
        part.format(
            RESQ_DATABASE_HOST=database_host,
            RESQ_DATABASE_PORT="5432",
            RESQ_DATABASE_NAME="resq",
            RESQ_DATABASE_USER="resq",
            RESQ_DATABASE_PASSWORD="resq-validation",
        )
        for part in smoke.command
    ]

    try:
        client.images.get(smoke.image)
    except docker.errors.ImageNotFound:
        client.images.pull(smoke.image)

    container = None
    started = monotonic()
    try:
        container = client.containers.create(
            smoke.image,
            command=command,
            name=None,
            network=network_name,
            environment=environment,
            labels={"com.resq.smoke": "true"},
            network_disabled=False,
        )
        container.start()
        result = container.wait(timeout=smoke.timeout_seconds)
        status = result.get("StatusCode", 1)
        output = container.logs(stdout=True, stderr=True).decode("utf-8", errors="replace").strip()
        duration = monotonic() - started
        if status == 0:
            return True, duration, output or "Smoke-test command completed successfully."
        return False, duration, output or f"Smoke-test command exited with code {status}."
    except docker.errors.DockerException as exc:
        return False, monotonic() - started, str(exc)
    finally:
        if container is not None:
            try:
                container.remove(force=True, v=True)
            except docker.errors.DockerException:
                pass
