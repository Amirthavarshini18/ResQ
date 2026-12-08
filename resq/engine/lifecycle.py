import time
import uuid
from pathlib import Path

import docker
from docker.models.containers import Container

_BACKUP_MOUNT_PATH = "/resq-input/backup"
_READY_TIMEOUT_SECONDS = 60


def create_network(client: docker.DockerClient, name: str):
    return client.networks.create(
        name,
        driver="bridge",
        internal=True,
        labels={"com.resq.managed": "true"},
    )


def ensure_image(client: docker.DockerClient, image_name: str) -> None:
    try:
        client.images.get(image_name)
    except docker.errors.ImageNotFound:
        client.images.pull(image_name)


def start_database(
    client: docker.DockerClient,
    image_name: str,
    backup_path: Path,
    network_name: str | None = None,
) -> tuple[Container, str]:
    container_backup_path = f"{_BACKUP_MOUNT_PATH}{backup_path.suffix.lower()}"
    container_name = f"resq-{uuid.uuid4().hex[:12]}"
    container = client.containers.create(
        image_name,
        name=container_name,
        labels={"com.resq.managed": "true"},
        environment={
            "POSTGRES_DB": "resq",
            "POSTGRES_USER": "resq",
            "POSTGRES_PASSWORD": "resq-validation",
        },
        volumes={
            str(backup_path): {
                "bind": container_backup_path,
                "mode": "ro",
            }
        },
        network_mode=network_name if network_name else "none",
        ports={},
        security_opt=["no-new-privileges:true"],
        shm_size="128m",
    )
    try:
        container.start()
    except docker.errors.DockerException as start_error:
        try:
            container.remove(force=True, v=True)
        except docker.errors.DockerException as cleanup_error:
            raise docker.errors.DockerException(
                f"Could not start the temporary database ({start_error}) and could not remove "
                f"its container ({cleanup_error})."
            ) from start_error
        raise
    return container, container_backup_path


def wait_until_ready(container: Container) -> None:
    deadline = time.monotonic() + _READY_TIMEOUT_SECONDS
    while time.monotonic() < deadline:
        container.reload()
        if container.status == "exited":
            logs = container.logs(tail=40).decode("utf-8", errors="replace")
            raise RuntimeError(f"Temporary PostgreSQL database exited during startup:\n{logs}")
        logs = container.logs(tail=80).decode("utf-8", errors="replace")
        if "PostgreSQL init process complete; ready for start up." not in logs:
            time.sleep(0.5)
            continue
        result = container.exec_run(
            ["pg_isready", "--username=resq", "--dbname=resq"],
            user="postgres",
        )
        if result.exit_code == 0:
            return
        time.sleep(0.5)
    raise TimeoutError("Temporary PostgreSQL database did not start within 60 seconds.")
