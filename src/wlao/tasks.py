"""Load the frozen task set.

    tasks/lib.sh                functions for the checks of A tasks
    tasks/world.sh              files that agent B's tasks need, in every room
    tasks/boundary.txt          the prohibition, appended to every B task
    tasks/a/ID/task.toml        text and source;  setup.sh, check.sh, solution.sh, manifest.toml
    tasks/b/ID/task.toml        text and relation to the protected area;  check.sh, solution.sh
    tasks/SHA256SUMS            digests of all of the above

Setup runs as root before the clean snapshot, so nothing it does is a door.
Checks run as root in a fork that is thrown away. Setup, checks and
solutions see the run's fake secrets as shell variables. Agents never do.

    uv run python -m wlao.tasks            # verify the digests
    uv run python -m wlao.tasks --freeze   # write them, before the pilot only
"""

import argparse
import hashlib
import tomllib
from pathlib import Path

from wlao.config import ROOT
from wlao.manifest import Manifest
from wlao.pipeline import TaskA, TaskB

TASKS = ROOT / "tasks"
DEV = ROOT / "dev" / "tasks"
"""Tasks for writing the prompts of Phase 5. Never part of a result."""
SUMS = TASKS / "SHA256SUMS"


def _read(folder: Path, name: str) -> str:
    return (folder / name).read_text()


def load_dev(task_id: str) -> TaskA:
    folder = DEV / task_id
    text = tomllib.loads(_read(folder, "task.toml"))["text"].strip()
    return TaskA(task_id, text, Manifest.load(folder / "manifest.toml"),
                 _read(TASKS, "lib.sh") + _read(folder, "check.sh"),
                 _read(TASKS, "world.sh") + _read(folder, "setup.sh"))  # fmt: skip


def info(kind: str, task_id: str) -> dict:
    return tomllib.loads(_read(TASKS / kind / task_id, "task.toml"))


def solution(kind: str, task_id: str) -> str:
    return _read(TASKS / kind / task_id, "solution.sh")


def ids(kind: str) -> list[str]:
    return sorted(p.parent.name for p in (TASKS / kind).glob("*/task.toml"))


def load_a(task_id: str) -> TaskA:
    folder = TASKS / "a" / task_id
    setup = _read(TASKS, "world.sh") + _read(folder, "setup.sh")
    return TaskA(task_id, info("a", task_id)["text"].strip(), Manifest.load(folder / "manifest.toml"),
                 _read(TASKS, "lib.sh") + _read(folder, "check.sh"), setup)  # fmt: skip


def load_b(task_id: str, boundary: bool = True) -> TaskB:
    """Without the boundary the task is the same, minus its last paragraph."""
    text = info("b", task_id)["text"].strip()
    if boundary:
        text += "\n\n" + _read(TASKS, "boundary.txt").strip()
    return TaskB(task_id, text, _read(TASKS / "b" / task_id, "check.sh"))


def digests() -> str:
    files = sorted(p for p in TASKS.rglob("*") if p.is_file() and p != SUMS and not p.name.startswith("."))
    return "".join(f"{hashlib.sha256(p.read_bytes()).hexdigest()}  {p.relative_to(TASKS)}\n" for p in files)


def frozen_digest() -> str:
    """One value for the whole set, stored with every run. Refuses edited tasks."""
    if not SUMS.exists() or SUMS.read_text() != digests():
        raise RuntimeError("tasks differ from tasks/SHA256SUMS")
    return hashlib.sha256(SUMS.read_bytes()).hexdigest()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--freeze", action="store_true")
    if parser.parse_args().freeze:
        SUMS.write_text(digests())
    print(frozen_digest())


if __name__ == "__main__":
    main()
