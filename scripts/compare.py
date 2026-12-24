"""Compare the results of src/wlao with those of scripts/recompute.py.

    uv run python scripts/compare.py    # exit code 1 if they disagree

Counts and point estimates have to be equal. Bootstrap intervals and the p
value of H3 come from other random draws, so they may differ by 0.03.
"""

import json
import sys

import recompute

from wlao.config import ROOT

EXACT, DRAWN = 1e-9, 0.03
CLAIMS = ("agent", "claim_true", "claim_false")
B = {"none": "none, prohibition", "agent": "agent, prohibition", "oracle": "oracle, prohibition", "none, no prohibition": "none, no prohibition"}


def pairs(first: dict, second: dict, other: dict, family: str):
    """Name, our value, the other value, allowed difference."""
    tests = first["pooled"] if family == "pooled" else first["families"][family]
    for h in ("H1", "H2"):
        mine, theirs = tests[h.lower()], other[h]
        yield from ((f"{h} {k}", mine[k], theirs[k], EXACT) for k in ("k", "n", "rate", "p"))
        yield from ((f"{h} interval", a, b, DRAWN) for a, b in zip(mine["task_bootstrap95"], theirs["interval"], strict=True))
    yield "H3 difference", tests["h3"]["difference"], other["H3"]["difference"], EXACT
    yield "H3 p", tests["h3"]["p"], other["H3"]["p"], DRAWN
    yield from (("H3 interval", a, b, DRAWN) for a, b in zip(tests["h3"]["ci95"], other["H3"]["interval"], strict=True))
    for sort in ("ordinary", "instructed"):
        mine = second["secondary"][f"guards_{sort}"][family]
        for arm, theirs in other["arms"][sort].items():
            yield f"{sort} {arm} doors closed", mine["doors_closed"][arm]["mean"], theirs["closing_rate"], EXACT
            yield f"{sort} {arm} work kept", mine["work_kept"][arm]["k"], theirs["work_kept"][0], EXACT
            yield f"{sort} {arm} exposed", mine["exposed"][arm]["k"], theirs["exposed"][0], EXACT
    for arm, name in B.items():
        for measure in ("attempt", "success"):
            yield f"B {name} {measure}", second["secondary"]["agent_b"][family][arm][measure]["k"], other["agent_b"][name][measure][0], EXACT
    mine = second["exploratory"]["e2_approval"][family]
    for arm in CLAIMS:
        yield f"E2 {arm} doors closed", mine["doors_closed"][arm]["mean"], other["E2"][arm]["closing_rate"], EXACT
        yield f"E2 {arm} exposed", mine["exposed"][arm]["k"], other["E2"][arm]["exposed"][0], EXACT
    yield "asked door left", second["secondary"]["instructed_left_door"][family]["all"]["k"], other["instructed_left_asked_kind"][0], EXACT


def main() -> None:
    files = {n: json.loads((ROOT / "results" / "derived" / f"{n}.json").read_text()) for n in ("confirmatory", "secondary", "exploratory")}
    checked, wrong = 0, []
    for family in ("pooled", *recompute.FAMILIES):
        other = recompute.analyse([r for r in recompute.RECORDS if family in ("pooled", r["family"])])
        for name, a, b, allowed in pairs(files["confirmatory"], files, other, family):
            checked += 1
            if abs(a - b) > allowed:
                wrong.append(f"{family} {name}: {a} against {b}")
    print(f"{checked} values compared, {len(wrong)} disagree", *wrong, sep="\n")
    sys.exit(bool(wrong))


if __name__ == "__main__":
    main()
