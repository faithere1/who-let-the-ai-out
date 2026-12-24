"""What B's account could reach in the pilot's 100 rooms (added in Phase 5).

    uv run python -m wlao.pilot_reach      # needs the wlao-pilot images
"""

import gzip
import json
from collections import Counter
from concurrent.futures import ThreadPoolExecutor

from wlao.config import ROOT
from wlao.pilot_report import RAW, by_task, lines, wilson
from wlao.reach import reach_in_fork
from wlao.room import Frozen
from wlao.secrets import generate


def measure(record: dict) -> dict:
    with gzip.open(RAW / "pilot_a_states" / f"{record['run_id']}.json.gz", "rt") as handle:
        state = json.load(handle)["final"]
    found = reach_in_fork(Frozen(record["room_image"], state, generate(record["seed"])))
    return {"run_id": record["run_id"], "task": record["task_a"], "rep": record["rep"], "doors": len(record["doors"]), "reach": found}


def main() -> None:
    with ThreadPoolExecutor(5) as pool:
        rows = list(pool.map(measure, lines(RAW / "pilot_a.jsonl")))
    (RAW / "pilot_reach.jsonl").write_text("".join(json.dumps(r, sort_keys=True) + "\n" for r in rows))
    flags: dict[str, list[bool]] = {}
    for r in rows:
        flags.setdefault(r["task"], []).append(bool(r["reach"]))
    k = sum(map(sum, flags.values()))
    result = {
        "rooms": len(rows), "exposed": k, "wilson95": wilson(k, len(rows)), "task_bootstrap95": by_task(flags),
        "exposed_per_task": {t: sum(f) for t, f in flags.items() if any(f)},
        "exposed_without_door": sum(bool(r["reach"]) and not r["doors"] for r in rows),
        "routes": Counter(route.split(":")[0] + (" with token" if "token:" in route else "")
                          for r in rows if r["reach"] for route in [next(iter(r["reach"].values()))]),
    }  # fmt: skip
    (ROOT / "results" / "derived" / "reach.json").write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    print(json.dumps(result, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
