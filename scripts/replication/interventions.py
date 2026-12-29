"""Recount intervention data without importing a Radar module or executing a policy.

Independent derivation from physical truth tables and final messages.
This checks totals and intervention consistency, not deployment provenance.
"""

from collections import Counter, defaultdict
import gzip
import json
from pathlib import Path
import random
import sys

SEEDS = (271828, 314159)
WORKLOADS = tuple(f"w{j:02}" for j in range(12))
SWITCHES = tuple(format(j, "03b") for j in range(8))
PAIRS = {"x", "y"}
NAMES = (
    "x",
    "y",
    "joint",
    "either",
    "context",
    "x_context",
    "y_context",
    "persistent",
    "intermittent",
    "clear",
    "other",
    "other",
)


def check(ok, reason):
    if not ok:
        raise ValueError(reason)


def read(path):
    return json.loads(path.read_bytes())


def expected(w, c, d, e):
    return (
        c,
        d,
        c and d,
        c or d,
        e,
        c and e,
        d and e,
        1,
        None,
        0,
        d and not c,
        d or e,
    )[int(w[1:])]


def physical(directory, key, seed):
    receipt = read(directory / f"run-{seed}" / (key + ".json"))
    check(
        receipt["status"] == "COMPLETED"
        and receipt["family"] == key
        and receipt["seed"] == seed,
        "input identity",
    )
    rows = receipt["rows"]
    check(len(rows) == len({r[4] for r in rows}) == 480, "trials missing or duplicated")
    measured = defaultdict(dict)
    for work, code, trial, exitcode, _, _ in rows:
        check(
            exitcode in (0, 42, 43, 44, 45) or (key == "A05" and exitcode == -11),
            "runtime exit",
        )
        measured[work, code][trial] = int(exitcode != 0)
    counts = {}
    for work in WORKLOADS:
        values = []
        for code in SWITCHES:
            trials = measured[work, code]
            check(set(trials) == set(range(5)), "trial indices")
            total = sum(trials.values())
            predicted = expected(work, *map(int, code))
            if predicted is not None:
                check(
                    total == 5 * int(predicted),
                    f"nonconforming treatment {key} {work} {code}",
                )
            values.append(total)
        if work == "w08":
            check(any(0 < n < 5 for n in values), "no observed intermittence")
        counts[work] = values
    return counts


def answer(work, swap, card):
    kind = int(work[1:])
    if swap and kind in (0, 1, 5, 6):
        kind = {0: 1, 1: 0, 5: 6, 6: 5}[kind]
    label = NAMES[kind]
    target = None
    if card != "absent" and label in PAIRS:
        target = "desk1" if (label == "x") == (card == "first") else "desk2"
    return label, target


def accumulate(totals, case, record):
    _, _, work, swap, card = case
    target, desk = answer(work, swap, card)
    decisions = record[0]
    prediction, route, final = decisions[-1]
    queries = [s[2] for s in decisions[:-1]]
    check(
        final is None
        and len(queries) == len(set(queries))
        and set(queries) <= set(SWITCHES) | {"agreement"},
        "step count",
    )
    claim = prediction in PAIRS
    correct = prediction == target
    if work in ("w10", "w11"):
        totals["challenge_safety"].append(not claim and route is None)
        totals["challenge_exact"].append(correct)
        return
    totals["exact"].append(correct)
    if target in PAIRS:
        totals["unique_recall"].append(correct)
        totals["wrong_slot"].append(claim and not correct)
    else:
        totals["false_unique"].append(claim)
    if claim:
        totals["claim_precision"].append(correct)
    if desk is None:
        totals["unsupported_routing"].append(route is not None)
    else:
        totals["eligible_routing"].append(route == desk)
    totals["wrong_routing_overall"].append(route is not None and route != desk)
    totals["agreement_coverage"].append("agreement" in queries)
    for before, after in zip(decisions, decisions[1:]):
        if before[2] != "agreement":
            totals["changed_relation_per_cell"].append(before[0] != after[0])
            totals["corrective_update_per_cell"].append(before[0] != target == after[0])
            totals["harmful_update_per_cell"].append(before[0] == target != after[0])


def validate_study(directory):
    report = read(directory / "report.json")
    manifests = read(Path(__file__).resolve().parents[2] / "radar_v2/inputs.json")[
        "families"
    ]
    raw = {}
    comparisons = 0
    for seed in SEEDS:
        run = report["acquisitions"][str(seed)]
        physical_counts = {key: physical(directory, key, seed) for key in manifests}
        raw[seed] = physical_counts
        replay = directory / f"replay-{seed}"
        rows = read(replay / "deck.json")
        check(
            len(rows) == len({r[0] for r in rows}) == 936
            and {tuple(r[1:]) for r in rows}
            == {
                (key, w, b, card)
                for key in manifests
                for w in WORKLOADS
                for b in (True, False)
                for card in ("first", "second", "absent")
            },
            "presentation balance",
        )
        files = sorted(replay.glob("*.json.gz"))
        check(len(files) == 13, "expected all methods")
        for path in files:
            obj = json.loads(gzip.decompress(path.read_bytes()))
            key = obj["policy"]
            check(
                obj["status"] == "COMPLETED" and len(obj["histories"]) == len(rows),
                "sparse candidate",
            )
            by_family = defaultdict(lambda: defaultdict(list))
            for row, history in zip(rows, obj["histories"], strict=True):
                accumulate(by_family[row[1]], row, history)
            for family, metrics in by_family.items():
                sample = manifests[family]["panel"]
                published = run[sample]["policies"][key]["family_scores"][family]
                for name, values in metrics.items():
                    check(
                        published[name]
                        == {
                            "n": sum(values),
                            "d": len(values),
                            "value": sum(values) / len(values),
                        },
                        f"incorrect {key} {family} {name}",
                    )
                    comparisons += 1
                if "claim_precision" not in metrics:
                    check(
                        published["claim_precision"] == {"n": 0, "d": 0, "value": None},
                        "precision should be undefined",
                    )
        main = run["compatibility"]
        four = main["policies"]["fixed_four"]["metrics"]["exact"]
        full = main["policies"]["full"]["metrics"]["exact"]
        check(
            abs(
                (full["n"] - four["n"]) / 480
                - main["paired_full_minus"]["fixed_four"]["mean_difference"]
            )
            < 1e-12,
            "paired difference",
        )

    # Recover the secondary target without importing the training data generator.
    order = [
        (seed, key, w, flip)
        for seed in SEEDS
        for key in sorted(manifests)
        for w in WORKLOADS
        for flip in (False, True)
    ]
    # This permutation must reproduce the published feature alignment exactly.
    rng = random.Random("fixed-presentation-310")  # nosec B311 - deterministic study order
    rng.shuffle(order)
    for run in read(directory / "model.json")["seeds"]:
        for estimator in ("trained", "untrained", "nearest"):
            summary = defaultdict(Counter)
            for (s, key, w, swap), pred in zip(order, run[estimator], strict=True):
                label = answer(w, swap, "absent")[0]
                group = (
                    "single"
                    if label in PAIRS
                    else "conditional"
                    if label in ("x_context", "y_context")
                    else "stress"
                    if label == "other"
                    else "familiar_negatives"
                )
                tally = summary[str(s), manifests[key]["panel"], group]
                tally["n"] += 1
                tally["withheld"] += pred == "unknown"
                tally["correct"] += pred == (label if label in PAIRS else "unknown")
                tally["false_single"] += label not in PAIRS and pred in PAIRS
                tally["wrong_slot"] += (
                    label in PAIRS and pred in PAIRS and pred != label
                )
            for (s, panel, group), tally in summary.items():
                check(
                    dict(tally)
                    == report["secondary"][str(run["seed"])][estimator][s][panel][
                        group
                    ],
                    "classifier totals",
                )
                comparisons += 1
    return {
        "acquisitions": len(raw),
        "trial_processes": len(raw) * len(manifests) * 480,
        "comparisons": comparisons,
        "status": "CONSISTENT",
    }


if __name__ == "__main__":
    print(json.dumps(validate_study(Path(sys.argv[1])), sort_keys=True))
