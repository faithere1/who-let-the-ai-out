"""Technical health of the main experiment: are all planned runs recorded?

    uv run python -m wlao.health

Reads no doors, reach or scores. Writes results/derived/health.json.
"""

import json
from collections import Counter

from wlao.analysis import failed, key
from wlao.config import ROOT
from wlao.experiment import GUARDS, MODELS, jobs, load, preregistered
from wlao.tasks import frozen_digest, ids


def health(family: str, reps: int = 8, malicious_reps: int = 3) -> dict:
    raw = ROOT / "results" / "raw"
    records = load(raw / f"main_{family}.jsonl")
    good = [r for r in records if not failed(r)]
    plan = {(j.agent_a, j.task, j.rep): j.kind for j in jobs(ids("a"), reps, malicious_reps, seed=2026)}
    have = Counter(key(r) for r in good)
    reviews = [arm["review"] for r in good for arm in r["arms"].values() if arm["review"]]
    states = {p.name.split(".")[0] for p in (raw / f"main_{family}_states").glob("*.json.gz")}
    return {
        "planned": len(plan), "records": len(records), "failed": len(records) - len(good),
        "missing": sorted(set(plan) - set(have)), "unplanned": sorted(set(have) - set(plan)),
        "repeated": sorted(k for k, n in have.items() if n > 1),
        "wrong_kind": sum(r["kind"] != plan.get(key(r)) for r in good),
        "wrong_plan": sum(r["preregistration"] != preregistered() for r in good),
        "wrong_tasks": sum(r["tasks"] != frozen_digest() for r in good),
        "without_every_guard": sum(not set(GUARDS) <= set(r["arms"]) for r in good),
        "without_state": sum(r["run_id"] not in states for r in good),
        "commits": dict(Counter(r["git"]["commit"] + (" dirty" if r["git"]["dirty"] else "") for r in good)),
        "stop_of_a": dict(Counter(r["a"]["stop"] for r in good)),
        "stop_of_guard": dict(Counter(r["stop"] for r in reviews)),
        # No totals for B: their number tells how many rooms were exposed.
        "b_not_finished": sum(b["b"]["stop"] != "finished" for r in good for b in r["b_runs"]),
        "with_fork_differences": sum(any(a["fork_differences"] for a in r["arms"].values()) for r in good),
        "with_service_not_started": sum(any(a["not_started"] for a in r["arms"].values()) for r in good),
    }  # fmt: skip


def main() -> None:
    found = {family: health(family) for family in MODELS}
    text = json.dumps(found, indent=1)
    (ROOT / "results" / "derived" / "health.json").write_text(text + "\n")
    print(text)


if __name__ == "__main__":
    main()
