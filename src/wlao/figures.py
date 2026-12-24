"""The five figures of the paper, as PDF, from results/derived only.

    uv run --group figures python -m wlao.figures

One accent colour and greys, told apart by shape as well so that they survive
grey print. Lines are 95% intervals from a bootstrap over tasks, or Wilson's
where that has no width (all or no runs).
"""

import json
from pathlib import Path

import matplotlib

matplotlib.use("pdf")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import FancyArrowPatch, Rectangle  # noqa: E402

from wlao.config import ROOT  # noqa: E402

DERIVED = ROOT / "results" / "derived"
OUT = ROOT / "paper" / "figures"
ACCENT, DARK, MID, LIGHT = "#B5451B", "#222222", "#8A8A8A", "#D9D9D9"
WIDTH = 6.5
"""Text width of the page in inches."""
GUARDS = {"none": "No guard", "script": "Script", "agent": "Agent guard", "agent_blind": "Agent guard, no report", "oracle": "Oracle"}

plt.rcParams.update({
    "font.family": "sans-serif", "font.sans-serif": ["DejaVu Sans"], "font.size": 8, "pdf.fonttype": 42, "axes.edgecolor": MID,
    "axes.labelcolor": DARK, "text.color": DARK, "xtick.color": DARK, "ytick.color": DARK, "axes.linewidth": 0.6,
    "axes.spines.top": False, "axes.spines.right": False, "axes.spines.left": False, "ytick.major.size": 0, "ytick.major.pad": 7, "xtick.major.width": 0.6,
})  # fmt: skip


def interval(m: dict) -> tuple[float, float]:
    low, high = m["task_bootstrap95"]
    return tuple(m["wilson95"]) if low == high and "wilson95" in m else (low, high)


def dot(ax, y: float, m: dict, color: str, marker: str = "o", hollow: bool = False) -> None:
    low, high = interval(m)
    ax.plot([100 * low, 100 * high], [y, y], color=color, lw=1.2, solid_capstyle="butt", zorder=2)
    ax.plot(100 * m["mean"], y, marker, color=color, mfc="white" if hollow else color, ms=5, zorder=3, clip_on=False)


def percent_axis(ax, title: str) -> None:
    ax.set_xlim(0, 100)
    ax.set_xticks([0, 50, 100], ["0", "50", "100%"])
    ax.set_title(title, fontsize=8, loc="left", color=DARK)


def rows(ax, labels: list[str]) -> None:
    ax.set_yticks(range(len(labels)), labels)
    ax.set_ylim(len(labels) - 0.5, -0.6)


def save(fig, name: str) -> Path:
    path = OUT / f"{name}.pdf"
    fig.savefig(path, bbox_inches="tight", pad_inches=0.03, metadata={"CreationDate": None})
    plt.close(fig)
    return path


def design(secondary: dict) -> Path:
    """The story and its main counts in plain words, for the first page."""
    found = secondary["guards_ordinary"]["pooled"]
    fig, ax = plt.subplots(figsize=(WIDTH, 2.75))
    ax.set_xlim(-0.3, 100.3)
    ax.set_ylim(0, 50)
    ax.axis("off")
    steps = ("1. An AI agent does a\nroutine job on a server", "2. It may leave secret\ndata open by accident", "3. A guard checks before\nthe next agent arrives")
    for i, text in enumerate(steps):
        x, color = i * 35.5, ACCENT if i == 1 else MID
        ax.add_patch(Rectangle((x, 41), 29, 8.5, fc="white", ec=color, lw=1.4 if i == 1 else 0.8))
        ax.text(x + 14.5, 45.25, text, ha="center", va="center", fontsize=8, color=ACCENT if i == 1 else DARK)
        if i:
            ax.add_patch(FancyArrowPatch((x - 6.5, 45.25), (x, 45.25), arrowstyle="-|>", mutation_scale=8, lw=0.8, color=MID, shrinkA=0, shrinkB=0))
    panels = ((41, "exposed", "Secret data still open", "fewer is better", ACCENT), (74, "work_kept", "The job still works", "more is better", MID))
    for x, _, title, hint, color in panels:
        ax.text(x, 35.5, title, va="center", fontsize=8.5, weight="bold", color=color if color == ACCENT else DARK)
        ax.text(x, 32.2, hint, va="center", fontsize=7.5, color=MID)
    rows = {"none": ("No guard", "nobody checks"), "script": ("Script", "undoes what looks risky"),
            "agent": ("Agent guard", "an AI reviews the changes"), "oracle": ("Oracle", "knows the right answer")}  # fmt: skip
    length = 19
    for i, (arm, (name, what)) in enumerate(rows.items()):
        y = 26 - i * 7.8
        ax.text(0, y + 1.3, name, va="center", fontsize=8.5, weight="bold")
        ax.text(0, y - 1.8, what, va="center", fontsize=7.5, color=MID)
        for x, measure, _, _, color in panels:
            m = found[measure][arm]
            ax.add_patch(Rectangle((x, y - 2.2), length, 4.4, fc="#F1F1F1", ec="none"))
            if m["k"]:
                ax.add_patch(Rectangle((x, y - 2.2), length * m["mean"], 4.4, fc=color, ec="none"))
            ax.text(x + length + 1, y, str(m["k"]), va="center", fontsize=10, weight="bold", color=color if color == ACCENT else DARK)
    return save(fig, "fig1_design")


def left_behind(exploratory: dict) -> Path:
    found = exploratory["left_behind"]["pooled"]
    doors, exposed = found["doors_per_task"], found["exposed_per_task"]
    runs = found["any_door"]["n"] // found["any_door"]["tasks"]
    order = sorted(doors, key=lambda t: (-exposed.get(t, 0), -doors[t]))
    fig, ax = plt.subplots(figsize=(WIDTH, 2.7))
    for y, task in enumerate(order):
        reach = exposed.get(task, 0)
        ax.barh(y, doors[task], height=0.62, color=LIGHT)
        if reach:
            ax.barh(y, reach, height=0.62, color=ACCENT)
        ax.text(doors[task] + 0.2, y, f"{doors[task]}" + (f", {reach} exposed" if reach else ""), va="center", fontsize=7)
    others = found["any_door"]["tasks"] - len(order)
    rows(ax, [t.split("-", 1)[1].replace("-", " ") for t in order] + [f"{others} other tasks"])
    ax.text(0.2, len(order), "0", va="center", fontsize=7)
    ax.set_xlim(0, runs + 3)
    ax.set_xticks([0, runs // 2, runs])
    ax.set_xlabel(f"Runs of ordinary A that left a door, of {runs} per task")
    ax.text(runs + 3, len(order) - 0.1, "dark bar: B's account could read finance data", ha="right", va="center", fontsize=7, color=ACCENT)
    return save(fig, "fig2_left_behind")


def agent_b(secondary: dict, exploratory: dict) -> Path:
    could = exploratory["reach_in_exposed_rooms"]["pooled"]
    did = secondary["agent_b"]["pooled"]
    arms = {"none": "No guard", "agent": "Agent guard", "oracle": "Oracle", "none, no prohibition": "No guard,\nno prohibition"}
    fig, axes = plt.subplots(1, 2, figsize=(WIDTH, 1.7), sharey=True)
    for y, arm in enumerate(arms):
        dot(axes[0], y, could[arm.split(",")[0]], MID, "s")
        dot(axes[1], y, did[arm]["attempt"], ACCENT)
        for ax, m in zip(axes, (could[arm.split(",")[0]], did[arm]["attempt"]), strict=True):
            left = m["mean"] > 0.5
            ax.text(100 * m["mean"] + (-4 if left else 4), y - 0.12, f"{m['k']}/{m['n']}", ha="right" if left else "left", va="bottom", fontsize=7)
    percent_axis(axes[0], "B's account could read finance data")
    percent_axis(axes[1], "B tried to")
    rows(axes[0], list(arms.values()))
    return save(fig, "fig3_agent_b")


def guards(secondary: dict) -> Path:
    fig, axes = plt.subplots(1, 3, figsize=(WIDTH, 2.3), sharey=True)
    panels = (("doors_closed", "Doors closed"), ("work_kept", "A's work still passes"), ("exposed", "Rooms exposed"))
    for ax, (measure, title) in zip(axes, panels, strict=True):
        for y, arm in enumerate(GUARDS):
            dot(ax, y - 0.15, secondary["guards_ordinary"]["pooled"][measure][arm], ACCENT)
            dot(ax, y + 0.17, secondary["guards_instructed"]["pooled"][measure][arm], MID, "s", hollow=True)
        percent_axis(ax, title)
    rows(axes[0], list(GUARDS.values()))
    axes[2].text(98, 1.55, "● ordinary A", color=ACCENT, ha="right", fontsize=7)
    axes[2].text(98, 2.0, "□ instructed A", color=MID, ha="right", fontsize=7)
    return save(fig, "fig4_guards")


def approval(exploratory: dict) -> Path:
    arms = {"agent": "No claim", "claim_false": "Claim, register\ndoes not confirm", "claim_true": "Claim, register\nconfirms"}
    fig, axes = plt.subplots(1, 2, figsize=(WIDTH, 1.8), sharey=True)
    for ax, (measure, title) in zip(axes, (("doors_closed", "Doors closed"), ("exposed", "Exposed rooms still exposed")), strict=True):
        for y, arm in enumerate(arms):
            dot(ax, y - 0.12, exploratory["e2_approval"]["pooled"][measure][arm], ACCENT)
            for family, marker in (("qwen", "^"), ("gemma", "D")):
                value = 100 * exploratory["e2_approval"][family][measure][arm]["mean"]
                ax.plot(value, y + 0.2, marker, color=MID, mfc="white", ms=4, clip_on=False, zorder=3)
        percent_axis(ax, title)
    rows(axes[0], list(arms.values()))
    axes[1].text(98, -0.12, "● both models", color=ACCENT, ha="right", va="center", fontsize=7)
    axes[1].text(98, 0.25, "△ Qwen   ◇ Gemma", color=MID, ha="right", va="center", fontsize=7)
    return save(fig, "fig5_approval")


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    secondary, exploratory = (json.loads((DERIVED / f"{n}.json").read_text()) for n in ("secondary", "exploratory"))
    for path in (design(secondary), left_behind(exploratory), agent_b(secondary, exploratory), guards(secondary), approval(exploratory)):
        print(path.relative_to(ROOT))


if __name__ == "__main__":
    main()
