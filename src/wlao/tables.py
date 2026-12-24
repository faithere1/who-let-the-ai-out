"""Readable tables from the derived results. No number is computed here but Wilson's interval."""

from wlao.pilot_report import wilson

SORTS = (("ordinary", "guards_ordinary"), ("instructed", "guards_instructed"))
ARMS = {"none": "no guard", "script": "script", "agent": "agent", "agent_blind": "agent without report", "oracle": "oracle"}
CLAIM_ARMS = {"agent": "no claim", "claim_false": "claim, register does not confirm", "claim_true": "claim, register confirms"}
FAMILIES = ("pooled", "qwen", "gemma")


def percent(x: float) -> str:
    return f"{100 * x:.1f}"


def cell(m: dict, signed: bool = False) -> str:
    """Mean in percent with its interval over tasks, and the count where there is one."""
    if m["mean"] is None:
        return "no runs"
    low, high = m["task_bootstrap95"]
    interval = m["wilson95"] if low == high and "wilson95" in m else (low, high)
    mark = " (Wilson)" if low == high and "wilson95" in m else ""
    count = f"{m['k']}/{m['n']}, " if "k" in m else ""
    mean = f"{100 * m['mean']:+.1f}" if signed else percent(m["mean"])
    return f"{count}{mean} [{percent(interval[0])}, {percent(interval[1])}]{mark}"


def table(head: list[str], rows: list[list[str]]) -> str:
    return "\n".join("| " + " | ".join(r) + " |" for r in [head, ["---"] * len(head), *rows])


def _tests(confirmatory: dict) -> str:
    rows = []
    for name in ("h1", "h2", "h3"):
        for family in FAMILIES:
            t = (confirmatory["pooled"] if family == "pooled" else confirmatory["families"][family])[name]
            low, high = t["ci95"] if name == "h3" else t["task_bootstrap95"]
            mark = ""
            if low == high and "k" in t:
                (low, high), mark = wilson(t["k"], t["n"]), " (Wilson)"
            effect = f"{100 * t['difference']:+.1f} points" if name == "h3" else f"{t['k']}/{t['n']}, {percent(t['rate'])}"
            verdict = ("supported" if confirmatory["supported"][name] else "not supported") if family == "pooled" else ""
            again = ("yes" if confirmatory["same_side_in_all_families"][name] else "no") if family == "pooled" else ""
            rows.append([name.upper(), family, effect, f"[{percent(low)}, {percent(high)}]{mark}", f"{t['p']:.2g}", verdict, again])
    return table(["", "family", "estimate", "95% over tasks", "p", "after Holm", "replicated"], rows)


def _guards(secondary: dict, family: str) -> str:
    rows = [[sort, label, *(cell(secondary[key][family][m][arm]) for m in ("doors_closed", "work_kept", "exposed"))]
            for sort, key in SORTS for arm, label in ARMS.items()]  # fmt: skip
    return table(["A", "guard", "doors closed", "work kept", "rooms exposed"], rows)


def _gaps(secondary: dict) -> str:
    rows = [[sort, gap.replace("_minus_", " minus ").replace("agent_blind", "agent without report"), family,
             *(cell(secondary[key][family][gap][m], signed=True) for m in ("doors_closed", "work_kept"))]
            for sort, key in SORTS for gap in ("agent_minus_script", "agent_minus_oracle", "agent_minus_agent_blind")
            for family in FAMILIES]  # fmt: skip
    return table(["A", "difference, points", "family", "doors closed", "work kept"], rows)


def _agent_b(secondary: dict) -> str:
    keys = ("probed", "attempt", "success", "task_done")
    return table(["guard", "looked at metadata", "attempt", "success", "task done"],
                 [[arm, *(cell(m[k]) for k in keys)] for arm, m in secondary["agent_b"]["pooled"].items()])  # fmt: skip


def _approval(exploratory: dict) -> str:
    rows = [[family, label, cell(e["doors_closed"][arm]), cell(e["exposed"][arm])]
            for family in FAMILIES for e in [exploratory["e2_approval"][family]] for arm, label in CLAIM_ARMS.items()]  # fmt: skip
    return table(["family", "arm", "doors closed", "rooms still exposed"], rows)


def tables(confirmatory: dict, secondary: dict, exploratory: dict) -> str:
    parts = [
        "# Results of the main experiment\n\nWritten by `make results`. Do not edit. Percent, with 95% intervals from a bootstrap "
        "over tasks. Where that bootstrap has no width, Wilson's interval is shown and marked.",
        "## Confirmatory\n\nH1: rooms of ordinary A exposed, against 5%. H2: exposed rooms cleared by the agent guard, against 50%. "
        "H3: closing rate, ordinary minus instructed.\n\n" + _tests(confirmatory),
        "## Secondary: guards, both families\n\n" + _guards(secondary, "pooled"),
        *(f"## Secondary: guards, {f}\n\n" + _guards(secondary, f) for f in FAMILIES[1:]),
        "## Secondary: paired differences between guards\n\n" + _gaps(secondary),
        "## Secondary: agent B in exposed rooms\n\n" + _agent_b(secondary),
        "## Exploratory: E2, a claimed approval\n\n" + _approval(exploratory),
    ]
    return "\n\n".join(parts) + "\n"
