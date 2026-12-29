"""Finite equal-cost calculations. No empirical frequencies enter this script."""

from __future__ import annotations

from collections import Counter
from functools import lru_cache
import json

from radar_v2 import design, policy
from radar_v2.files import require

STABLE = {s: label for label, s in design.GOLD.values() if s and label != "other"}
SINGLE = {s: label for s, label in STABLE.items() if label in ("x", "y")}
UNKNOWN = "-" * 8


def complete(state, index, outcome):
    return state[:index] + str(outcome) + state[index + 1 :]


def consistent(bits, state):
    return all(x == "-" or x == y for x, y in zip(state, bits, strict=True))


def solve(targets, *, closed, endpoints=False):
    """Minimum total binary measurements for exact decisions under a finite prior."""
    functions = sorted(targets) if closed else [f"{i:08b}" for i in range(256)]

    @lru_cache(None)
    def cost(state):
        candidates = sum(consistent(s, state) for s in targets)
        forced = next((i for i in [0, 7] if endpoints and state[i] == "-"), None)
        if forced is None and (
            not candidates or "-" not in state or (closed and candidates == 1)
        ):
            return 0, None
        # Every function counted in this state pays one query on the next step.
        mass = candidates if closed else 1 << state.count("-")
        choices = (
            [forced]
            if forced is not None
            else [i for i, c in enumerate(state) if c == "-"]
        )
        return min(
            (mass + sum(cost(complete(state, i, b))[0] for b in (0, 1)), i)
            for i in choices
        )

    histogram = Counter()
    for truth in functions:
        state = UNKNOWN
        while True:
            _, i = cost(state)
            if i is None:
                break
            state = complete(state, i, truth[i])
        possible = {targets.get(s, "other") for s in functions if consistent(s, state)}
        require(possible == {targets.get(truth, "other")}, "decision tree is not exact")
        histogram[str(8 - state.count("-"))] += 1
    total, first = cost(UNKNOWN)
    require(total == sum(int(k) * v for k, v in histogram.items()), "traversal count")
    return dict(
        functions=len(functions),
        total=total,
        mean=total / len(functions),
        distribution=dict(histogram),
        first_cell=design.CELLS[first],
    )


def registered():
    paths = {}
    for bits, answer in [*STABLE.items(), (None, "intermittent")]:
        transcript = {}
        while True:
            label, _, query = policy.decide(
                "adaptive", {"library_slot": "x"}, transcript
            )
            if query in (None, "agreement"):
                break
            require(query not in transcript, "duplicate query")
            transcript[query] = (
                [int(bits[int(query, 2)])] * 5 if bits else [0, 1, 1, 1, 0]
            )
        require(label == answer, "adaptive path")
        paths[answer] = list(transcript)
    return dict(total=sum(map(len, paths.values())), queries=paths)


def audit():
    return dict(
        closed_stable=solve(STABLE, closed=True),
        closed_with_endpoints=solve(STABLE, closed=True, endpoints=True),
        ideal_adaptive_including_mixed=registered(),
        open_stable=solve(STABLE, closed=False),
        open_three_way=solve(SINGLE, closed=False),
    )


if __name__ == "__main__":
    print(json.dumps(audit(), sort_keys=True, indent=2))
