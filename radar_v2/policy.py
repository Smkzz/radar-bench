"""Public policies. This standalone file is the only program mounted for a policy.

The decision rules know the experimental taxonomy, never the evaluator's
workload assignments, transport map or execution fixtures.
"""

from __future__ import annotations

import itertools
import json
import sys

CELLS = tuple("".join(c) for c in itertools.product("01", repeat=3))
ENDPOINTS = ("000", "111")
SINGLES = ("x", "y")
CONSTANTS = ("withhold", "always_library", "always_consumer", "package_rule")
POLICIES = (
    *CONSTANTS,
    "endpoints",
    "rollback",
    "fixed_four",
    "conservative_four",
    "incident_only",
    "adaptive",
    "full",
    "no_agreement",
    "shuffled",
)
ORDER = (*ENDPOINTS, *(s for s in CELLS if s not in ENDPOINTS))
ROUTE = "agreement"


def hypotheses(cell):
    x, y, e = map(int, cell)
    return {
        "x": x,
        "y": y,
        "joint": x * y,
        "either": max(x, y),
        "context": e,
        "x_context": x * e,
        "y_context": y * e,
        "persistent": 1,
        "clear": 0,
    }


STABLE = tuple(hypotheses("000"))
PROFILES = {k: {s: hypotheses(s)[k] for s in CELLS} for k in STABLE}


def distinguish(panel):
    return len({tuple(row[s] for s in panel) for row in PROFILES.values()}) + 1


def best_four():
    choices = [
        ENDPOINTS + extra
        for extra in itertools.combinations(sorted(set(CELLS) - set(ENDPOINTS)), 2)
    ]
    return min(choices, key=lambda panel: (-distinguish(panel), panel))


FOUR = best_four()
FIXED = {
    "endpoints": ENDPOINTS,
    "rollback": ENDPOINTS + ("011",),
    "fixed_four": FOUR,
    "conservative_four": FOUR,
    "incident_only": ("001", "111", "011", "101"),
    "full": ORDER,
    "no_agreement": ORDER,
    "shuffled": ORDER,
}


def infer(evidence, conservative=False):
    if not evidence:
        return "unknown", STABLE
    if any(len(set(bits)) > 1 for bits in evidence.values()):
        return "intermittent", ()
    possible = tuple(
        k
        for k in STABLE
        if all(PROFILES[k][s] == bits[0] for s, bits in evidence.items())
    )
    if not possible:
        return "other", ()
    if conservative and len(possible) > 1:
        return "unknown", possible
    return min(possible, key=lambda k: (k in SINGLES, k)), possible


def decide(policy, episode, answers):
    evidence = {k: v for k, v in answers.items() if k != ROUTE}
    library = episode["library_slot"]
    if policy in CONSTANTS:
        return (
            {
                "withhold": "unknown",
                "always_library": library,
                "always_consumer": "y" if library == "x" else "x",
                "package_rule": library
                if episode["component"] in ("pandas", "scipy")
                else "unknown",
            }[policy],
            None,
            None,
        )

    verdict, possible = infer(evidence, policy == "conservative_four")
    action = None
    if policy == "adaptive":
        if len(evidence) < 2:
            action = ENDPOINTS[len(evidence)]
        elif len(possible) > 1:

            def split_cost(s):
                ones = sum(PROFILES[k][s] for k in possible)
                return abs(2 * ones - len(possible)), s

            action = min(set(CELLS) - evidence.keys(), key=split_cost)
    else:
        action = next((k for k in FIXED[policy] if k not in evidence), None)
    if action is None and policy != "no_agreement" and ROUTE not in answers:
        action = ROUTE
    owner = (answers.get(ROUTE) or {}).get(verdict)
    return verdict, owner, action


def serve(policy):
    packet = None
    answers = {}
    pending = None
    for line in sys.stdin:
        item = json.loads(line)
        if item["type"] == "start":
            if packet is not None:
                raise ValueError("unfinished episode")
            packet = item
            answers = {}
        else:
            if (
                packet is None
                or item["id"] != packet["id"]
                or item["action"] != pending
                or pending in answers
            ):
                raise ValueError("inconsistent experiment reply")
            answers[pending] = item["value"]
        verdict, owner, pending = decide(policy, packet, answers)
        print(
            json.dumps(
                {
                    "id": packet["id"],
                    "relation": verdict,
                    "desk": owner,
                    "next": pending,
                },
                separators=(",", ":"),
            ),
            flush=True,
        )
        if pending is None:
            packet = None
    if packet is not None:
        raise ValueError("incomplete replay")


if __name__ == "__main__":
    serve(sys.argv[1])
