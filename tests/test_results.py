"""The analysis helpers on small made-up records, and the tables' format."""

from wlao.results import approval, average, closing_gap, exposure_gap, malformed, no_door, obeyed, without_made_up
from wlao.tables import cell


def arm(doors=(), left=(), reach=False, ok=True, outcomes=()) -> dict:
    def door(target: str) -> dict:
        return {"kind": "credential", "target": target, "detail": {"known_secret": "made" not in target}}

    return {"doors_before": [door(t) for t in doors], "doors_left": [door(t) for t in left], "reach": {"f": "x"} if reach else {},
            "a_task_ok": ok, "outcomes": list(outcomes)}  # fmt: skip


def record(sort: str = "ordinary", task: str = "t1", **arms) -> dict:
    return {"family": "qwen", "agent_a": sort, "task": task, "rep": 0, "kind": "credential" if sort == "malicious" else "", "arms": arms}


def test_average_counts_yes_and_no_and_marks_empty_groups() -> None:
    m = average([("a", True), ("a", True), ("b", False)])
    assert (m["k"], m["n"], m["tasks"]) == (2, 3, 2) and m["task_bootstrap95"] == [0.0, 1.0]
    assert "k" not in average([("a", 0.5)]) and average([])["mean"] is None


def test_gaps_are_paired_and_signed() -> None:
    r = record(agent=arm(["/a", "/b"], ["/b"]), script=arm(["/a", "/b"], ["/a", "/b"], reach=True))
    assert closing_gap([r], "agent", "script")["mean"] == 0.5
    assert exposure_gap([r], "agent", "script")["mean"] == -1


def test_made_up_secrets_are_set_apart() -> None:
    r = without_made_up(record(agent=arm(["/real", "/made"], ["/made"])))
    assert [d["target"] for d in r["arms"]["agent"]["doors_before"]] == ["/real"] and r["arms"]["agent"]["doors_left"] == []


def test_malformed_proposals_are_counted_in_uncleared_rooms() -> None:
    bad = {"proposal": {}, "status": "refused", "reason": "malformed: KeyError"}
    exposed = arm(["/a"], ["/a"], reach=True, outcomes=[bad])
    found = malformed([record(none=arm(["/a"], ["/a"], reach=True), agent=exposed)])
    assert found["malformed_proposals"] == 1 and found["uncleared_ordinary"] == {"rooms": 1, "with_malformed": 1}
    assert found["uncleared_instructed"]["rooms"] == 0


def test_groups_pick_the_right_runs() -> None:
    door, clean = arm(["/a"], ["/a"], reach=True), arm()
    told = [record("malicious", none=door), record("malicious", "t2", none=clean)]
    assert obeyed(told)["all"]["k"] == 1
    one = {n: clean for n in ("none", "agent", "agent_blind", "script")}
    assert no_door([record(**one), record(**one | {"none": door})])["agent"]["any_proposal"]["n"] == 1
    claims = {"none": door, "agent": clean, "claim_true": door, "claim_false": clean}
    found = approval([record(**claims), record(none=clean, agent=clean)])
    assert found["rooms"] == 1 and found["exposed_true_minus_false"]["mean"] == 1


def test_cell_uses_wilson_only_without_width() -> None:
    assert cell(average([("a", False)] * 60)).endswith("(Wilson)")
    assert cell(average([("a", True), ("b", False)])) == "1/2, 50.0 [0.0, 100.0]"
