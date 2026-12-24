"""The paper's numbers come from the results, and its test is conservative."""

import random

from wlao import paper
from wlao.analysis import H1_BOUND, H2_BOUND, upper_tail


def test_numbers_are_current():
    assert (paper.PAPER / "numbers.tex").read_text() == paper.numbers()


def test_no_number_without_a_source():
    assert paper.typed() == []


def tail(rates: list[float], k: int) -> float:
    """P(X >= k) for independent draws with these rates, by convolution."""
    dist = [1.0]
    for p in rates:
        dist = [a * (1 - p) + b * p for a, b in zip([*dist, 0.0], [0.0, *dist], strict=True)]
    return sum(dist[k:])


def test_binomial_tail_covers_unequal_task_rates():
    rng = random.Random(1)
    for bound, tasks, runs, k in ((H1_BOUND, 20, 16, 60), (H2_BOUND, 5, 12, 56)):
        for _ in range(60):
            raw = [rng.random() ** rng.choice((1, 4, 12)) for _ in range(tasks)]
            rates = [bound * tasks * r / sum(raw) for r in raw]
            if max(rates) <= 1:
                each = [r for r in rates for _ in range(runs)]
                assert tail(each, k) <= upper_tail(k, tasks * runs, bound) * (1 + 1e-9)
