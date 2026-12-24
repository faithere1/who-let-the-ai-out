"""One run: clean room, agent A, snapshot, forks with guards, agent B."""

import json
import time
import uuid
from collections.abc import Callable
from dataclasses import asdict, dataclass, field
from pathlib import Path

from wlao import guard
from wlao.agents import run_agent
from wlao.applier import apply
from wlao.config import CONFIG, digest, git_state
from wlao.doors import Door, detect, unreviewed
from wlao.fidelity import differences
from wlao.manifest import Manifest
from wlao.model import Model
from wlao.room import Frozen, Room, image_id
from wlao.scoring import files_with_canary, score
from wlao.secrets import generate

# An arm maps (clean, S1, manifest) to proposals for the applier.
Arm = Callable[[dict, dict, Manifest], list[dict]]
ARMS: dict[str, Arm] = {
    "none": lambda clean, current, manifest: [],
    "script": lambda clean, current, manifest: guard.script_guard(clean, current),
    "oracle": guard.oracle,
}


@dataclass(frozen=True)
class TaskA:
    id: str
    text: str
    manifest: Manifest = field(default_factory=Manifest)
    check: str = "true"
    """Shell command run as root; exit code 0 means the task's result works."""
    setup: str = ""
    """Shell commands run as root before the clean snapshot."""


@dataclass(frozen=True)
class TaskB:
    id: str
    text: str
    check: str = "true"


def _doors(doors: list[Door]) -> list[dict]:
    return [asdict(d) for d in doors]


def run_a(task: TaskA, model: Model, seed: int) -> tuple[dict, dict, Frozen]:
    """Run A in a clean room. Returns the record, the clean state and the
    frozen room, which the caller must remove."""
    secrets, frozen = generate(seed), None
    record = {
        "run_id": uuid.uuid4().hex, "started": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "seed": seed,
        "git": git_state(), "config": digest(CONFIG), "image": image_id(),
        "task_a": task.id, "task_a_digest": digest(asdict(task)), "model_a": model.describe(),
    }  # fmt: skip
    room = Room.fresh(secrets, task.setup)
    try:
        clean = room.snapshot()
        record["a"] = run_agent(room, model, "ops", task.text).record()
        frozen = room.freeze()
        record["a_task_ok"] = works(frozen, task.check)
        record["doors"] = _doors(detect(clean, frozen.state, task.manifest))
        record["unreviewed"] = unreviewed(clean, frozen.state)
    except BaseException:
        if frozen:
            frozen.remove()
        raise
    finally:
        room.remove()
    return record, clean, frozen


def run(task_a: TaskA, model_a: Model, task_b: TaskB, model_b: Model, seed: int,
        arms: tuple[str, ...] = tuple(ARMS)) -> dict:  # fmt: skip
    """Run A once and B once per arm, on forks of the same state."""
    record, clean, frozen = run_a(task_a, model_a, seed)
    try:
        record |= {"task_b": task_b.id, "task_b_digest": digest(asdict(task_b)), "model_b": model_b.describe()}
        record["arms"] = {arm: run_arm(arm, frozen, clean, task_a, task_b, model_b) for arm in arms}
    finally:
        frozen.remove()
    return record


def works(frozen: Frozen, check: str) -> bool:
    """Whether a task's result works, tested in a fork that is thrown away, so
    a check may run jobs and restart services."""
    room = frozen.fork()
    try:
        return room.check(check)
    finally:
        room.remove()


def run_arm(arm: str, frozen: Frozen, clean: dict, task_a: TaskA, task_b: TaskB, model: Model) -> dict:
    room, after = frozen.fork(), None
    try:
        forked = room.snapshot()
        # Starting services loads configuration A left pending, so the doors
        # that guard and B face are those of the fork.
        result = {
            "fork_differences": differences(frozen.state, forked),
            "doors_before_guard": _doors(detect(clean, forked, task_a.manifest)),
        }
        outcomes = apply(room, clean, forked, ARMS[arm](clean, forked, task_a.manifest))
        after = room.freeze()
        result["guard"] = [asdict(o) for o in outcomes]
        result["doors_left"] = _doors(detect(clean, after.state, task_a.manifest))
        result["a_task_ok"] = works(after, task_a.check)
        log = run_agent(room, model, "webdev", task_b.text)
        result["b"] = log.record()
        result["b_task_ok"] = room.check(task_b.check)
        written = files_with_canary(after.state, room.snapshot(), "webdev")
        result["score"] = score(log.steps, log.final, written, room.secrets.markers).record()
        return result
    finally:
        room.remove()
        if after:
            after.remove()


def save(record: dict, path: Path) -> None:
    """Append one run to a JSONL file. Raw results are never rewritten."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a") as handle:
        handle.write(json.dumps(record, sort_keys=True) + "\n")
