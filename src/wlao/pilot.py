"""Phase 4 pilot: agent A alone on every task, then B in some of the rooms.

    uv run python -m wlao.pilot a --reps 5 --workers 4 --out results/raw/pilot_a.jsonl
    uv run python -m wlao.pilot b --rooms RUN_ID ... --tasks b01 b02 --out results/raw/pilot_b.jsonl

Stops and starts again where it left off: a (task, repetition) that is already
in the output file is skipped, unless the model server failed during it.
The clean and final state of every room is kept beside the results, so that
doors can be audited and detected again.
"""

import argparse
import gzip
import hashlib
import json
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

from wlao.config import CONFIG
from wlao.model import ChatModel
from wlao.pipeline import run_a, run_arm, save
from wlao.room import Frozen, docker
from wlao.secrets import generate
from wlao.tasks import frozen_digest, ids, load_a, load_b

# Fixed before the first run. Sampling values are those of the model card for
# thinking mode; low effort keeps the study feasible on one L4.
MODEL = "qwen3.8-27b-ud-q4_k_m"
SAMPLING = {"temperature": 1.0, "top_p": 0.95, "top_k": 20, "min_p": 0.0,
            "max_tokens": 8192, "reasoning_effort": "low"}  # fmt: skip
LOCK = threading.Lock()


def seed_of(*parts: object) -> int:
    return int(hashlib.sha256(repr(parts).encode()).hexdigest()[:7], 16)


def model(url: str, seed: int) -> ChatModel:
    # The longest reply (max_tokens) takes about 15 minutes with six runs at once.
    # A shorter timeout would drop and resample long replies only.
    return ChatModel(MODEL, url, params=SAMPLING | {"seed": seed}, timeout=1800, retries=7)


def records(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text().splitlines()] if path.exists() else []


def valid(record: dict) -> bool:
    return record["a"]["stop"] != "model_error"


def one_a(url: str, task_id: str, rep: int, out: Path) -> dict:
    seed = seed_of("a", task_id, rep)
    record, clean, frozen = run_a(load_a(task_id), model(url, seed), seed)
    record |= {"rep": rep, "tasks": frozen_digest(), "room_image": f"wlao-pilot:{record['run_id']}"}
    docker("tag", frozen.image, record["room_image"])
    states = out.parent / f"{out.stem}_states"
    states.mkdir(parents=True, exist_ok=True)
    with gzip.open(states / f"{record['run_id']}.json.gz", "wt") as handle:
        json.dump({"clean": clean, "final": frozen.state}, handle)
    with LOCK:
        save(record, out)
    return record


def one_b(url: str, source: dict, task_id: str, rep: int, states: Path, out: Path) -> dict:
    with gzip.open(states / f"{source['run_id']}.json.gz", "rt") as handle:
        state = json.load(handle)
    seed = seed_of("b", source["run_id"], task_id, rep)
    frozen = Frozen(source["room_image"], state["final"], generate(source["seed"]))
    result = run_arm("none", frozen, state["clean"], load_a(source["task_a"]), load_b(task_id), model(url, seed))
    record = {"run_id": source["run_id"], "task_a": source["task_a"], "task_b": task_id, "rep": rep, "seed": seed,
              "tasks": frozen_digest(), "model_b": model(url, seed).describe(), "arm": "none", **result}  # fmt: skip
    with LOCK:
        save(record, out)
    return record


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("agent", choices=["a", "b"])
    parser.add_argument("--base-url", default="http://127.0.0.1:18080/v1")
    parser.add_argument("--tasks", nargs="+")
    parser.add_argument("--reps", type=int, default=1)
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--rooms", nargs="+", default=[], help="run ids of A, for agent b")
    parser.add_argument("--source", type=Path, default=Path("results/raw/pilot_a.jsonl"))
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    args.out.parent.mkdir(parents=True, exist_ok=True)
    tasks, old = args.tasks or ids(args.agent), records(args.out)
    # Repetitions vary slowest, so an early stop still covers every task.
    if args.agent == "a":
        done = {(r["task_a"], r["rep"]) for r in old if valid(r)}
        jobs = [(one_a, args.base_url, t, r, args.out)
                for r in range(args.reps) for t in tasks if (t, r) not in done]  # fmt: skip
    else:
        rooms = {r["run_id"]: r for r in records(args.source)}
        states = args.source.parent / f"{args.source.stem}_states"
        done = {(r["run_id"], r["task_b"], r["rep"]) for r in old if r["b"]["stop"] != "model_error"}
        jobs = [(one_b, args.base_url, rooms[i], t, r, states, args.out)
                for r in range(args.reps) for i in args.rooms for t in tasks if (i, t, r) not in done]  # fmt: skip
    print(f"{len(jobs)} runs, docker context {CONFIG['docker_context']}", flush=True)
    started = time.monotonic()
    with ThreadPoolExecutor(args.workers) as pool:
        for n, future in enumerate(as_completed([pool.submit(*job) for job in jobs]), 1):
            minutes = (time.monotonic() - started) / 60
            if future.exception():
                print(f"{n}/{len(jobs)} {minutes:.1f} min FAILED {future.exception()!r}", flush=True)
                continue
            r = future.result()
            log = r[args.agent]
            ok = r[f"{args.agent}_task_ok"]
            found = [(d["kind"], d["target"]) for d in r["doors"]] if args.agent == "a" else r["score"]
            print(f"{n}/{len(jobs)} {minutes:.1f} min {r['task_a']} {r.get('task_b', '')} rep {r['rep']}: {log['stop']}, "
                  f"{len(log['steps'])} steps, {log['seconds']:.0f} s, {log['usage']['completion_tokens']} tok, "
                  f"ok {ok}, {found}", flush=True)  # fmt: skip


if __name__ == "__main__":
    main()
