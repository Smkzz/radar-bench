"""Exploratory design sensitivity using ideal signatures only. No acquired outcomes."""

from itertools import combinations
import json

from radar_v2 import policy
from scripts.replication import alternatives

CELLS = policy.CELLS
IDEAL = {k: {s: [bit] * 5 for s, bit in v.items()} for k, v in policy.PROFILES.items()}
IDEAL["intermittent"] = {s: [1, 0, 1, 0, 1] for s in CELLS}


def best(k, endpoints):
    """Count distinguishable equivalence classes for a fixed subset of cells."""
    sets = [
        subset
        for subset in combinations(CELLS, k)
        if not endpoints or set(policy.ENDPOINTS) <= set(subset)
    ]
    if not sets:
        return None

    def resolved(subset):
        return len({tuple(sum(table[s]) for s in subset) for table in IDEAL.values()})

    counts = {subset: resolved(subset) for subset in sets}
    maximum = max(counts.values())
    winners = [subset for subset, n in counts.items() if n == maximum]
    return {
        "upper_bound_out_of_ten": maximum,
        "optimal_subsets": len(winners),
        "subsets_checked": len(sets),
        "example": list(winners[0]),
    }


def classify(name, table):
    if name in alternatives.PANELS:
        return alternatives.relation(
            {c: table[c] for c in alternatives.PANELS[name]}, name == "one_outlier"
        )
    observed = {}
    while True:
        label, _, query = policy.decide(name, {"library_slot": "x"}, observed)
        if query is None:
            return label
        if query in observed:
            raise ValueError("duplicate policy request")
        observed[query] = table.get(query)


def single_flip(name):
    """Flip exactly one readout out of the 40 in a stable matrix."""
    events = correct = wrong_claim = withheld = inferred_intermittence = 0
    for target, table in IDEAL.items():
        if target == "intermittent":
            continue
        for cell in CELLS:
            for i in range(5):
                modified = {k: list(v) for k, v in table.items()}
                modified[cell][i] = 1 - modified[cell][i]
                decision = classify(name, modified)
                events += 1
                correct += decision == target
                wrong_claim += decision in policy.SINGLES and decision != target
                withheld += decision not in policy.SINGLES
                inferred_intermittence += decision == "intermittent"
    return dict(
        stable_readout_corruptions=events,
        underlying_relation_recovered=correct,
        wrong_single_claims=wrong_claim,
        withheld_single=withheld,
        labeled_intermittent=inferred_intermittence,
    )


def all_binary_relations(name):
    """Enumerate all 256 stable binary response surfaces rather than assuming a case prior."""
    counts = {"unmodeled": 0, "wrong_single": 0, "other": 0, "complete_correct": 0}
    trained = {
        tuple(d[s][0] for s in CELLS): t
        for t, d in IDEAL.items()
        if t != "intermittent"
    }
    for index in range(256):
        bits = tuple(map(int, format(index, "08b")))
        response = {s: [b] * 5 for s, b in zip(CELLS, bits, strict=True)}
        decision = classify(name, response)
        if bits in trained:
            counts["complete_correct"] += decision == trained[bits]
        else:
            counts["unmodeled"] += 1
            counts["wrong_single"] += decision in policy.SINGLES
            counts["other"] += decision == "other"
    return counts


def intermittent_sensitivity(p):
    # Independent trials with identical intermittent-failure probability.
    uniform = p**5 + (1 - p) ** 5
    one = 5 * (p**4 * (1 - p) + p * (1 - p) ** 4)
    return dict(
        p=p,
        strict_detection=1 - uniform**8,
        tolerant_detection=1 - uniform**8 - 8 * one * uniform**7,
    )


def audit():
    return {
        "iid_intermittence": [
            intermittent_sensitivity(p) for p in (0.01, 0.05, 0.10, 0.20, 0.50)
        ],
        "scope": "Design calculations only. No observed frequency or production prior.",
        "fixed_query_capacity": {
            str(k): {
                "endpoints_required": best(k, True),
                "unrestricted": best(k, False),
            }
            for k in range(1, 9)
        },
        "sensitivity": {
            p: {
                "one_readout_error": single_flip(p),
                "all_stable_tables": all_binary_relations(p),
            }
            for p in (
                "fixed_four",
                "conservative_four",
                "adaptive",
                "full",
                *alternatives.PANELS,
            )
        },
    }


if __name__ == "__main__":
    print(json.dumps(audit(), sort_keys=True, indent=2))
