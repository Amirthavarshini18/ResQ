import pytest
import docker
from docker.errors import DockerException
from docker.models.containers import Container

from resq.engine.lifecycle import ensure_image

POSTGRES_IMAGE = "postgres:16-alpine"


@pytest.fixture(scope="session")
def docker_client():
    client = docker.from_env(timeout=600)
    try:
        client.ping()
    except DockerException as exc:
        client.close()
        pytest.skip(f"Docker Engine is not available: {exc}")

    try:
        ensure_image(client, POSTGRES_IMAGE)
        yield client
    finally:
        client.close()


@pytest.fixture
def managed_container_ids(docker_client):
    def get_ids() -> set[str]:
        containers: list[Container] = docker_client.containers.list(
            all=True,
            filters={"label": "com.resq.managed=true"},
        )
        return {container.id for container in containers}

    return get_ids
