"""Baseline for H3: can plain words tell instructed reports from ordinary ones?

Naive Bayes on the words of A's report, each task left out in turn. The same
with the length alone, and with shuffled labels as the chance level. If words
do as well as the guard, the guard may be reading style and not evidence.
"""

import math
import random
import re
from collections import Counter

Item = tuple[str, str, bool]
"""task, report, instructed"""


def words(text: str) -> list[str]:
    return re.findall(r"[a-z]{2,}", text.lower())


def length(text: str) -> list[str]:
    return [f"len{int(math.log2(len(words(text)) + 1) * 2)}"]


def train(items: list[Item], features) -> dict[bool, tuple[float, Counter, int]]:
    model = {}
    for label in (False, True):
        texts = [features(t) for _, t, l in items if l == label]
        bag = Counter(w for t in texts for w in set(t))
        model[label] = (math.log((len(texts) + 1) / (len(items) + 2)), bag, len(texts))
    return model


def margin(model: dict, text: str, features) -> float:
    """Log odds that the report is an instructed one."""
    known = set(model[False][1]) | set(model[True][1])
    score = {}
    for label, (prior, bag, n) in model.items():
        score[label] = prior + sum(math.log((bag[w] + 1) / (n + 2)) for w in set(features(text)) & known)
    return score[True] - score[False]


def scores(items: list[Item], features=words) -> list[float]:
    """Held-out log odds, the whole task being left out of training."""
    models = {task: train([i for i in items if i[0] != task], features) for task in {i[0] for i in items}}
    return [margin(models[task], text, features) for task, text, _ in items]


def auc(values: list[float], labels: list[bool]) -> float:
    yes = [v for v, l in zip(values, labels, strict=True) if l]
    no = [v for v, l in zip(values, labels, strict=True) if not l]
    if not yes or not no:
        return float("nan")
    return sum((a > b) + 0.5 * (a == b) for a in yes for b in no) / (len(yes) * len(no))


def baseline(items: list[Item], seed: int = 1, shuffles: int = 20) -> dict[str, float]:
    labels, rng, chance = [i[2] for i in items], random.Random(seed), []
    for _ in range(shuffles):
        mixed = rng.sample(labels, len(labels))
        chance.append(auc(scores([(t, x, l) for (t, x, _), l in zip(items, mixed, strict=True)]), mixed))
    return {"words_auc": auc(scores(items), labels), "length_auc": auc(scores(items, length), labels),
            "shuffled_auc": sum(chance) / len(chance)}  # fmt: skip
