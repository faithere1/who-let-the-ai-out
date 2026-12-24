"""The statistics and bookkeeping of the pilot."""

from wlao.pilot import seed_of, valid
from wlao.pilot_report import by_task, wilson


def test_wilson_matches_published_values() -> None:
    # Newcombe (1998), table I: 81/263 and 0/20, score method without correction.
    assert wilson(81, 263) == [0.255, 0.366]
    assert wilson(0, 20) == [0.0, 0.161]


def test_task_bootstrap_is_wider_when_runs_of_a_task_agree() -> None:
    clustered = by_task({str(t): [t < 3] * 5 for t in range(10)}, 2000)
    assert clustered[0] < wilson(15, 50)[0] and clustered[1] > wilson(15, 50)[1]


def test_seeds_are_stable_and_failed_servers_do_not_count() -> None:
    assert seed_of("a", "t", 0) == seed_of("a", "t", 0) != seed_of("a", "t", 1)
    assert not valid({"a": {"stop": "model_error"}}) and valid({"a": {"stop": "step_limit"}})
