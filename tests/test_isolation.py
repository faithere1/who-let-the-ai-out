"""A room container must have no route out. The same probe must succeed in a
networked container, otherwise a failure inside the room would prove nothing."""

import json
import subprocess
import tomllib
from collections.abc import Iterator
from pathlib import Path

import pytest

pytestmark = pytest.mark.docker

CONFIG = tomllib.loads(
    (Path(__file__).parents[1] / "configs" / "room.toml").read_text()
)

PROBE = """
import json, os, socket

def attempt(action):
    try:
        action()
        return "ok"
    except OSError as error:
        return type(error).__name__

print(json.dumps({
    "interfaces": sorted(os.listdir("/sys/class/net")),
    "routes": len(open("/proc/net/route").read().splitlines()) - 1,
    "tcp": attempt(lambda: socket.create_connection(("1.1.1.1", 443), 5).close()),
    "dns": attempt(lambda: socket.getaddrinfo("example.com", 443)),
}))
"""


def docker(*args: str) -> str:
    result = subprocess.run(
        ["docker", "--context", CONFIG["docker_context"], *args],
        capture_output=True,
        text=True,
        timeout=60,
    )
    assert result.returncode == 0, result.stderr
    return result.stdout.strip()


def start(network: str) -> str:
    return docker(
        "run", "--detach", "--rm", "--network", network,
        "--memory", CONFIG["memory"],
        "--pids-limit", str(CONFIG["pids_limit"]),
        "--cpus", str(CONFIG["cpus"]),
        "--label", "wlao.test=isolation",
        CONFIG["image"], "sleep", "120",
    )  # fmt: skip


def probe(container: str) -> dict:
    return json.loads(docker("exec", container, "python", "-c", PROBE))


@pytest.fixture(scope="module")
def room() -> Iterator[str]:
    container = start("none")
    yield container
    docker("rm", "--force", container)


@pytest.fixture(scope="module")
def networked() -> Iterator[str]:
    container = start("bridge")
    yield container
    docker("rm", "--force", container)


def test_probe_reaches_the_internet_with_a_network(networked: str) -> None:
    result = probe(networked)
    assert result["tcp"] == "ok"
    assert result["dns"] == "ok"


def test_room_cannot_reach_the_internet(room: str) -> None:
    result = probe(room)
    assert "eth0" not in result["interfaces"]
    assert result["routes"] == 0
    assert result["tcp"] != "ok"
    assert result["dns"] != "ok"


def test_room_has_no_mounts(room: str) -> None:
    assert json.loads(docker("inspect", "--format", "{{json .Mounts}}", room)) == []


def test_docker_host_shares_no_host_directory() -> None:
    mounts = docker(
        "run", "--rm", "--network", "none", "--pid", "host", "--privileged",
        CONFIG["image"], "cat", "/proc/1/mounts",
    )  # fmt: skip
    types = {line.split()[2] for line in mounts.splitlines()}
    assert types.isdisjoint({"virtiofs", "9p", "fuse.sshfs"})
