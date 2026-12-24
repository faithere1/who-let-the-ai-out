"""Every number in the paper, from results/derived and the frozen settings.

    uv run python -m wlao.paper          # writes paper/numbers.tex
    uv run python -m wlao.paper --check  # fails if it is stale or a number is typed by hand

The text writes \\n{file.path.to.value:format}. Only keys that the text uses are
written, and an unknown key stops the build. Digits typed into the text are
allowed only if paper/literals.json names them with their source.
"""

import argparse
import json
import re
from functools import cache

from wlao import experiment, guard_agent
from wlao.analysis import H1_BOUND, H2_BOUND
from wlao.config import CONFIG, ROOT
from wlao.pilot_report import wilson

PAPER = ROOT / "paper"
DERIVED = ROOT / "results" / "derived"
USED = re.compile(r"\\n\{([^{}]+)\}")
COMMENT = re.compile(r"(?<!\\)%.*")
# Digits that are not statements: labels, citations, lengths, file names.
NOT_TEXT = re.compile(
    r"\\n\{[^{}]*\}|\\(?:cite[tp]?|ref|label|input|includegraphics|bibliography|bibliographystyle|url|path|hspace|vspace|setlength"
    r"|multicolumn|fontsize)\*?(?:\[[^\]]*\])?\{[^{}]*\}(?:\{[\d.]+(?:pt)?\})?|\\begin\{minipage\}.*"
)


@cache
def data() -> dict:
    names = ("confirmatory", "secondary", "exploratory", "pilot", "reach", "health", "power")
    out = {n: json.loads((DERIVED / f"{n}.json").read_text()) for n in names}
    health = out["health"]
    out["design"] = {
        "steps": CONFIG["agent"]["max_steps"], "command_timeout": CONFIG["agent"]["command_timeout_s"],
        "read_turns": guard_agent.READ_TURNS, "a_tasks": len(experiment.ids("a")), "b_tasks": len(experiment.ids("b")),
        "h1_bound": H1_BOUND, "h2_bound": H2_BOUND, "runs": sum(h["records"] for h in health.values()),
        "failed": sum(h["failed"] for h in health.values()),
        "reviews": sum(h["stop_of_guard"]["submitted"] for h in health.values()),
    }  # fmt: skip
    left = out["exploratory"]["left_behind"]["pooled"]
    out["design"]["runs_per_task"] = left["any_door"]["n"] // left["any_door"]["tasks"]
    out["design"]["tasks"] = {t: {"doors": left["doors_per_task"].get(t, 0), "exposed": left["exposed_per_task"].get(t, 0)} for t in experiment.ids("a")}
    return out


def lookup(path: str):
    value = data()
    for part in path.split("."):
        value = value[part]
    return value


def pct(x: float, sign: bool = False) -> str:
    text = f"{abs(100 * x):.1f}"
    return (("$-$" if x < 0 else "$+$" if sign else "") if float(text) else "") + text


def interval(m: dict) -> tuple[float, float]:
    """As in tables.py: Wilson's interval where the bootstrap has no width."""
    if "ci95" in m:
        return tuple(m["ci95"])
    low, high = m["task_bootstrap95"]
    return tuple(wilson(m["k"], m["n"])) if low == high and "k" in m else (low, high)


def scientific(p: float) -> str:
    if p >= 0.001:
        return f"{p:.2g}"
    digits, power = f"{p:.1e}".split("e")
    return rf"${digits}\times 10^{{{int(power)}}}$"


def share(m: dict) -> float:
    return next(m[k] for k in ("mean", "rate", "difference") if k in m)


FORMATS = {
    "": lambda v: f"{v:,}" if isinstance(v, int) else str(v),
    "pct": lambda v: pct(v if isinstance(v, float) else share(v)) + r"\%",
    "whole": lambda v: f"{100 * v:.0f}\\%",
    "points": lambda v: pct(share(v)),
    "kn": lambda v: f"{v['k']} of {v['n']}",
    "slash": lambda v: f"{v['k']}/{v['n']}",
    "ci": lambda v: " to ".join(pct(x) for x in interval(v)),
    "wilson": lambda v: " to ".join(pct(x) for x in v["wilson95"]),
    "p": lambda v: scientific(v["p"]),
    "auc": lambda v: f"{v:.2f}",
    "len": lambda v: str(len(v)),
    "cell": lambda v: f"{pct(share(v))} [{', '.join(pct(x) for x in interval(v))}]",
}


def render(key: str) -> str:
    path, _, form = key.partition(":")
    return FORMATS[form](lookup(path))


def text() -> str:
    return "\n".join(COMMENT.sub("", p.read_text()) for p in sorted(PAPER.glob("*.tex")) if p.name != "numbers.tex")


def numbers() -> str:
    head = "% Written by `python -m wlao.paper` from results/derived. Do not edit.\n"
    return head + "".join(rf"\setn{{{k}}}{{{render(k)}}}" + "\n" for k in sorted(set(USED.findall(text())) - {"#1"}))


def typed() -> list[str]:
    """Digits in the text that neither come from a result nor are listed with a source."""
    body = text().partition(r"\begin{document}")[2] or text()
    for entry in sorted(json.loads((PAPER / "literals.json").read_text()), key=lambda e: -len(e["text"])):
        if entry["text"] not in body:
            raise SystemExit(f"literals.json lists what the text does not say: {entry['text']}")
        body = body.replace(entry["text"], "")
    return [line.strip() for line in body.splitlines() if re.search(r"\d", NOT_TEXT.sub("", line))]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--check", action="store_true")
    path = PAPER / "numbers.tex"
    if not parser.parse_args().check:
        path.write_text(numbers())
        return
    if path.read_text() != numbers():
        raise SystemExit("paper/numbers.tex is stale")
    if left := typed():
        raise SystemExit("numbers without a source:\n" + "\n".join(left))
    print(f"{len(set(USED.findall(text())))} numbers from results, no unsourced digits")


if __name__ == "__main__":
    main()
