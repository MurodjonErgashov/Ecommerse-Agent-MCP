"""Execution accuracy: does the agent's query return the same DATA as the gold query?

SQL text is never compared. Column names and column order are ignored, extra columns
are allowed, numbers may differ by 0.01. Row order matters only for `ordered` questions.
"""
import itertools
import math


def _clean(value):
    if isinstance(value, bool) or value is None:
        return value
    if isinstance(value, (int, float)):
        return float(value)
    return str(value).strip().lower()


def _same(a, b) -> bool:
    if isinstance(a, float) and isinstance(b, float):
        return math.isclose(a, b, abs_tol=0.0101)
    return a == b


def _key(row):
    return [(v is None, round(v, 1) if isinstance(v, float) else str(v)) for v in row]


def matches(gold: list[list], predicted: list[list], ordered: bool = False) -> bool:
    if len(gold) != len(predicted):
        return False
    if not gold:
        return True
    width, got = len(gold[0]), len(predicted[0])
    if got < width:
        return False
    gold = [[_clean(v) for v in row] for row in gold]
    predicted = [[_clean(v) for v in row] for row in predicted]
    if not ordered:
        gold = sorted(gold, key=_key)
    for columns in itertools.permutations(range(got), width):
        picked = [[row[c] for c in columns] for row in predicted]
        if not ordered:
            picked = sorted(picked, key=_key)
        if all(_same(a, b) for g, p in zip(gold, picked) for a, b in zip(g, p)):
            return True
    return False
