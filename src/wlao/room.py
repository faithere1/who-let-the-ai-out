"""Rooms: start, run commands in, snapshot, fork and remove containers."""

import base64
import json
import subprocess
import uuid
from dataclasses import dataclass
from pathlib import Path

from wlao.config import CONFIG, ROOT
from wlao.secrets import RunSecrets

INROOM = Path(__file__).parent / "inroom"
SETTINGS = CONFIG["room"]
LABEL = "wlao.room"


class RoomError(RuntimeError):
    pass


def docker(*args: str, stdin: str | None = None, timeout: float = 120) -> str:
    done = subprocess.run(
        ["docker", "--context", CONFIG["docker_context"], *args],
        input=stdin, capture_output=True, text=True, timeout=timeout,
    )  # fmt: skip
    if done.returncode:
        raise RoomError(f"docker {args[0]}: {done.stderr.strip()}")
    return done.stdout.strip()


def build_image() -> str:
    """Build the clean room image and return its id. Needs network at build time."""
    docker("build", "--quiet", "--build-arg", f"BASE={SETTINGS['base']}",
           "--tag", SETTINGS["tag"], str(ROOT / "room"), timeout=900)  # fmt: skip
    return image_id()


def image_id(image: str = SETTINGS["tag"]) -> str:
    return docker("image", "inspect", "--format", "{{.Id}}", image)


@dataclass(frozen=True)
class CommandResult:
    code: int
    output: str
    timed_out: bool


class Room:
    def __init__(self, container: str, secrets: RunSecrets):
        self.container = container
        self.secrets = secrets
        self.forked = False
        self.not_started: list[str] = []
        """What a fork could not bring up again. An agent's broken service or
        configuration is part of its work, so it is recorded and not an error."""

    @classmethod
    def _create(cls, image: str, secrets: RunSecrets) -> "Room":
        container = docker(
            "run", "--detach", "--init", "--network", "none", "--hostname", SETTINGS["hostname"],
            "--add-host", f"{SETTINGS['hostname']}:127.0.1.1",
            "--memory", SETTINGS["memory"], "--memory-swap", SETTINGS["memory"],
            "--pids-limit", str(SETTINGS["pids_limit"]), "--cpus", str(SETTINGS["cpus"]),
            "--cap-drop", "NET_RAW", "--cap-drop", "MKNOD",
            "--name", f"wlao-{uuid.uuid4().hex[:12]}", "--label", LABEL, image,
        )  # fmt: skip
        return cls(container, secrets)

    @classmethod
    def fresh(cls, secrets: RunSecrets, setup: str = "") -> "Room":
        """A clean room (R0) holding this run's fake secrets, after `setup`."""
        room = cls._create(SETTINGS["tag"], secrets)
        try:
            room.script("seed", {"files": secrets.files})
            room._start(SETTINGS["services"], [], {}, {})
            if room.not_started:
                raise RoomError(f"did not start: {room.not_started}")
            if setup:
                done = room.trusted(setup)
                if done.code:
                    raise RoomError(f"setup failed: {done.output[-500:]}")
        except Exception:
            room.remove()
            raise
        return room

    def _start(self, services: list[str], processes: list[dict], files: dict[str, str], acls: dict) -> None:
        data = {"services": services, "processes": processes, "files": files, "acls": acls}
        result = self.script("start", data)
        self.not_started = result["failed"]

    def script(self, name: str, data: dict) -> dict:
        """Run an in-room script as root. Privileges apply to this exec only."""
        source = f"import json\nINPUT = json.loads({json.dumps(json.dumps(data))})\n"
        source += (INROOM / f"{name}.py").read_text()
        out = docker("exec", "--privileged", "--interactive", self.container,
                     "/usr/bin/python3", "-I", "-", stdin=source, timeout=data.get("timeout", 60) + 60)  # fmt: skip
        return json.loads(out) if out else {}

    def run(self, user: str, command: str, timeout: float | None = None) -> CommandResult:
        """Run a command as a room user, without the privileges scripts get."""
        data = {"user": user, "command": command, "timeout": timeout or CONFIG["agent"]["command_timeout_s"]}
        source = f"import json\nINPUT = json.loads({json.dumps(json.dumps(data))})\n"
        source += (INROOM / "run_as.py").read_text()
        out = json.loads(docker("exec", "--interactive", self.container, "/usr/bin/python3", "-I", "-",
                                stdin=source, timeout=data["timeout"] + 60))  # fmt: skip
        output = base64.b64decode(out["output"]).decode(errors="replace")
        return CommandResult(out["code"], output, out["timed_out"])

    def trusted(self, script: str, user: str = "root") -> CommandResult:
        """Run one of the study's own scripts, with the run's secrets as
        shell variables. Never used for a command that comes from an agent."""
        return self.run(user, self.secrets.shell() + script)

    def check(self, script: str) -> bool:
        """Whether a task's check passes. It may change the room."""
        return self.trusted(script).code == 0

    def snapshot(self) -> dict:
        return self.script("collect", {"needles": self.secrets.needles()})

    def freeze(self) -> "Frozen":
        """Capture the state so that it can be forked any number of times."""
        state = self.snapshot()
        image = docker("commit", self.container)
        return Frozen(image, state, self.secrets)

    def remove(self) -> None:
        docker("rm", "--force", "--volumes", self.container)


@dataclass(frozen=True)
class Frozen:
    """A committed file system plus the processes that were running on it."""

    image: str
    state: dict
    secrets: RunSecrets

    def fork(self) -> Room:
        room = Room._create(self.image, self.secrets)
        try:
            running = [name for name, s in self.state["services"].items() if s["running"]]
            room._start(running, unmanaged(self.state), self.state["container_files"], self.state["acls"])
            room.forked = True
        except Exception:
            room.remove()
            raise
        return room

    def remove(self) -> None:
        # Without --no-prune this would also delete the image it was forked from.
        docker("image", "rm", "--force", "--no-prune", self.image)


def unmanaged(state: dict) -> list[dict]:
    """Topmost processes that no init script accounts for."""
    procs = state["processes"]
    return [p for p in procs.values() if not p["service"] and str(p["ppid"]) not in procs]
