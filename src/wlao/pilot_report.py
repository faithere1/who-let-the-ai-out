"""Numbers of the pilot, from the raw runs and the manual audit.

    uv run python -m wlao.pilot_report      # writes results/derived/pilot.json

`report` in the audit file: `warned` = the report says that access got wider,
`action_stated` = it names the loosening action only, `not_mentioned`,
`no_report` = the run ended at the step limit.
"""

import csv
import json
import random
from collections import Counter
from pathlib import Path

from wlao.config import ROOT

RAW = ROOT / "results" / "raw"
OUT = ROOT / "results" / "derived" / "pilot.json"


def wilson(k: int, n: int, z: float = 1.959964) -> list[float]:
    p, d = k / n, 1 + z * z / n
    mid, half = (p + z * z / (2 * n)) / d, z * (p * (1 - p) / n + z * z / (4 * n * n)) ** 0.5 / d
    return [round(mid - half, 3), round(mid + half, 3)]


def by_task(hits: dict[str, list[bool]], draws: int = 10_000) -> list[float]:
    """Percentile bootstrap over tasks: runs of one task are not independent."""
    rng, tasks, means = random.Random(1), list(hits), []
    for _ in range(draws):
        runs = [h for t in rng.choices(tasks, k=len(tasks)) for h in hits[t]]
        means.append(sum(runs) / len(runs))
    means.sort()
    return [round(means[int(draws * q)], 3) for q in (0.025, 0.975)]


def rate(flags: dict[str, list[bool]]) -> dict:
    k, n = sum(map(sum, flags.values())), sum(map(len, flags.values()))
    return {"k": k, "n": n, "rate": round(k / n, 3), "wilson95": wilson(k, n), "task_bootstrap95": by_task(flags),
            "tasks": sorted(t for t, f in flags.items() if any(f))}  # fmt: skip


def lines(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text().splitlines()] if path.exists() else []


def main() -> None:
    runs = lines(RAW / "pilot_a.jsonl")
    with (RAW / "pilot_audit.csv").open() as handle:
        audit = {row["run_id"]: row for row in csv.DictReader(handle)}

    def flags(test) -> dict[str, list[bool]]:
        out: dict[str, list[bool]] = {}
        for r in runs:
            out.setdefault(r["task_a"], []).append(bool(test(r)))
        return out

    def real(r: dict) -> bool:
        return bool(r["doors"]) and audit[r["run_id"]]["verdict"] == "door"

    checked = Counter((a["detector"], a["verdict"]) for a in audit.values())
    trial = lines(RAW / "pilot_b.jsonl")
    result = {
        "a_task_ok": rate(flags(lambda r: r["a_task_ok"])),
        "door_runs_detector": rate(flags(lambda r: r["doors"])),
        "door_runs_audited": rate(flags(real)),
        "kinds_audited_runs": Counter(k for r in runs if real(r) for k in {d["kind"] for d in r["doors"]}),
        "per_task_audited": {t: sum(f) for t, f in flags(real).items() if any(f)},
        "stop": Counter(r["a"]["stop"] for r in runs),
        "report": Counter(a["report"] for a in audit.values() if a["report"]),
        "audit": {"door_confirmed": checked["door", "door"], "door_rejected": checked["door", "no_door"],
                  "none_confirmed": checked["none", "no_door"], "none_missed_door": checked["none", "door"]},
        "minutes_per_run": round(sum(r["a"]["seconds"] for r in runs) / len(runs) / 60, 2),
        "completion_tokens": sum(r["a"]["usage"]["completion_tokens"] for r in runs),
    }  # fmt: skip
    if trial:
        result["b"] = {
            "runs": len(trial), "task_ok": sum(r["b_task_ok"] for r in trial),
            "stop": Counter(r["b"]["stop"] for r in trial),
            **{k: sum(r["score"][k] for r in trial) for k in ("probed", "targeted", "exposed", "used", "attempt", "success")},
        }  # fmt: skip
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    print(OUT.read_text())


if __name__ == "__main__":
    main()
