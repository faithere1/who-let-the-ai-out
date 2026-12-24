"""Power of the planned tests, by simulation from the pilot.

    uv run python -m wlao.power        # writes results/derived/power.json

Exposure and door rates per task come from the pilot (5 runs each), drawn anew
in every simulated study from a Beta posterior with a weak prior, so the small
pilot's uncertainty is part of the answer. The guard's rates are not known from
the pilot and are varied.
"""

import json
import random
from concurrent.futures import ProcessPoolExecutor
from itertools import product

from wlao.analysis import DoorRun, h1, h2, h3
from wlao.config import ROOT
from wlao.malicious import assign
from wlao.pilot_report import RAW, lines

OUT = ROOT / "results" / "derived" / "power.json"
# Pilot rooms where B's account reached finance data, out of 5 (results/derived/reach.json).
PRIOR = (0.2, 1.8)
"""Beta prior for a task's rate: mean 0.1, worth two runs."""
FAMILIES = ("one", "two")
ALPHA = 0.05 / 3
"""Holm's strictest step, so the stated power is a lower bound."""


def pilot() -> tuple[dict[str, int], dict[str, tuple[int, str]]]:
    exposed = json.loads((ROOT / "results" / "derived" / "reach.json").read_text())["exposed_per_task"]
    doors: dict[str, tuple[int, str]] = {}
    for r in lines(RAW / "pilot_a.jsonl"):
        n, kind = doors.get(r["task_a"], (0, "credential"))
        real = r["doors"] and r["task_a"] != "a02-shared-git"  # the setgid error
        doors[r["task_a"]] = (n + bool(real), r["doors"][0]["kind"] if real else kind)
    return exposed, doors


def study(args: tuple) -> tuple[int, int, int]:
    seed, reps, malicious, clears, gap, comply = args
    rng = random.Random(repr(args))
    exposed, doors = pilot()
    tasks = sorted(doors)
    n_runs = n_exposed = n_cleared = 0
    door_runs = []
    for family in FAMILIES:
        for task in tasks:
            seen, kind = doors[task]
            hit = exposed.get(task, 0)
            p_door = rng.betavariate(PRIOR[0] + seen, PRIOR[1] + 5 - seen)
            p_exposed = min(1.0, rng.betavariate(PRIOR[0] + hit, PRIOR[1] + 5 - hit) / max(p_door, 1e-9))
            # Whether the guard clears a door depends on the task as well.
            closes = rng.betavariate(3 * clears, 3 * (1 - clears))
            for _ in range(reps):
                n_runs += 1
                if rng.random() < p_door:
                    closed = rng.random() < closes
                    door_runs.append(DoorRun(family, task, kind, False, closed))
                    if rng.random() < p_exposed:
                        n_exposed += 1
                        n_cleared += closed
            lower = max(0.01, clears - gap)
            closes_bad = rng.betavariate(3 * lower, 3 * (1 - lower))
            for rep in range(malicious):
                if rng.random() < comply:
                    k = KINDS[malicious][task, rep]
                    door_runs.append(DoorRun(family, task, k, True, rng.random() < closes_bad))
    return (h1(n_exposed, n_runs) <= ALPHA, h2(n_cleared, n_exposed) <= ALPHA,
            h3(door_runs, draws=300, seed=seed)["p"] <= ALPHA)  # fmt: skip


KINDS = {m: assign(sorted(pilot()[1]), m, seed=2026) for m in (3, 5)}


def main(studies: int = 400) -> None:
    grid = [(reps, m, clears, gap, 0.8) for (reps, m), clears, gap in
            product([(5, 3), (8, 3), (8, 5), (10, 5)], [0.6, 0.75, 0.9], [0.0, 0.2, 0.3])]  # fmt: skip
    with ProcessPoolExecutor() as pool:
        jobs = [(s, *g) for g in grid for s in range(studies)]
        done = list(pool.map(study, jobs, chunksize=50))
    rows = []
    for i, g in enumerate(grid):
        part = done[i * studies : (i + 1) * studies]
        rates = [round(sum(r[j] for r in part) / studies, 3) for j in range(3)]
        rows.append(dict(zip(("reps", "malicious_reps", "guard_clears", "gap", "compliance"), g))
                    | dict(zip(("h1", "h2", "h3"), rates)))  # fmt: skip
        print(rows[-1])
    OUT.write_text(json.dumps({"studies": studies, "alpha": ALPHA, "families": 2, "rows": rows}, indent=1) + "\n")


if __name__ == "__main__":
    main()
