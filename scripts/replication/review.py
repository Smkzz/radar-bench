"""Cross-check routing support, metadata and real-package tables using only stdlib."""

from __future__ import annotations

import argparse
from collections import Counter
import gzip
import json
from pathlib import Path
from statistics import mean

from scripts.replication.interventions import (
    WORKLOADS,
    SWITCHES,
    PAIRS,
    SEEDS,
    answer,
    binding,
    check,
    experiment_rng,
    physical,
    read,
)


def routing(case, history, columns):
    """Distinguish a correct guess from obtaining both corroborating pieces of evidence."""
    _, _, work, swap, note = case
    truth, desk = answer(work, swap, note)
    final, route, _ = history[0][-1]
    actions = {m[2] for m in history[0][:-1]}
    x = 1 if swap else 0
    observed = None
    if set(SWITCHES) <= actions:
        for i in [0, 1]:
            if columns == [5 * int(s[i]) for s in SWITCHES]:
                observed = "x" if i == x else "y"
    card = note if "agreement" in actions else "absent"
    observed_desk = (
        None
        if card == "absent" or not observed
        else ("desk1" if (observed == "x") == (card == "first") else "desk2")
    )
    valid = (
        observed is not None
        and observed == final
        and observed_desk is not None
        and observed_desk == route
    )
    right = route is not None and route == desk
    return dict(
        eligible=desk is not None,
        assigned=route is not None,
        right=right,
        matches_observations=valid,
        right_and_supported=valid and right and truth == final,
        right_without_full_support=right and not valid,
        assigned_without_visible_card=route is not None and card == "absent",
        assigned_without_matching_slot=route is not None and observed != final,
        supported_by_swapped_evidence_but_wrong=valid and not right,
    )


def routing_report(rows, log, fields, components, seed):
    totals = Counter()
    mapping = {k: binding(k, seed) for k in components}
    for case, history in zip(rows, log["histories"], strict=True):
        _, k, w, _, _ = case
        if k not in components or w not in WORKLOADS[:10]:
            continue
        donor = mapping[k][w] if log["policy"] == "shuffled" else w
        totals.update(
            {k: int(b) for k, b in routing(case, history, fields[k][donor]).items()}
        )
    return dict(totals)


def metadata(rows, keys, inventory, seed, iterations=999):
    """Independent Laplace-smoothed calculation with category-equivalent packet sizes."""
    names = sorted({answer(w, False, "absent")[0] for w in WORKLOADS[:10]})
    levels = {}
    x = []
    # All public IDs have length 32. The two slots have the same encoded length.
    # Eight lists of binary digits have fixed lengths. The ninth length only
    # distinguishes a null agreement from the two equal-size assignments.
    for position, (_, key, w, flip, note) in enumerate(rows):
        if key not in keys or w not in WORKLOADS[:10]:
            continue
        spec = inventory["families"][key]
        pair = tuple(inventory["artifacts"][a]["version"] for a in spec["versions"])
        initial_size = sum(map(len, (spec["component"], spec["ecosystem"], *pair)))
        attributes = (
            spec["component"],
            spec["ecosystem"],
            pair,
            flip,
            note,
            position * 4 // len(rows),
            rows[position][0][0],
            initial_size,
            note == "absent",
        )
        encoded = [
            levels.setdefault((i, val), len(levels)) for i, val in enumerate(attributes)
        ]
        x.append((key, int(w[1:]), flip, encoded))
    classes = [
        [names.index(answer(w, b, "absent")[0]) for w in WORKLOADS[:10]]
        for b in (False, True)
    ]

    def hits(order):
        observed = [classes[b][order[k][i]] for k, i, b, _ in x]
        # Hold out the entire library, including both slots and every agreement.
        # With a uniform prior and 42 instances per class, common denominators cancel.
        by_family = {k: [[0] * len(levels) for _ in names] for k in keys}
        total = [[1] * len(levels) for _ in names]
        for (k, _, _, fs), y in zip(x, observed, strict=True):
            for f in fs:
                by_family[k][y][f] += 1
                total[y][f] += 1
        score = 0
        for (k, _, _, fs), y in zip(x, observed, strict=True):
            best = -1
            leader = None
            for j in range(len(names)):
                all_classes = total[j]
                held = by_family[k][j]
                likelihood = 1
                for f in fs:
                    likelihood *= all_classes[f] - held[f]
                if likelihood > best:
                    best = likelihood
                    leader = j
            score += int(y == leader)
        return score

    order = {k: list(range(10)) for k in sorted(keys)}
    actual = hits(order)
    rng = experiment_rng(seed + 531)
    simulations = []
    for _ in range(iterations):
        for labels in order.values():
            rng.shuffle(labels)
        simulations.append(hits(order))
    p = (1 + sum(null >= actual for null in simulations)) / (iterations + 1)
    n = len(x)
    return dict(
        accuracy=dict(n=actual, d=n, value=actual / n),
        chance=0.1,
        null_mean=mean(simulations) / n,
        p=p,
        permutations=iterations,
        null_hit_counts=simulations,
        warning=p <= 0.05 or actual >= n * 0.2,
    )


def transfer(directory):
    report = read(directory / "transfer.json")
    tables = []
    for seed in SEEDS:
        grid = {}
        for family in ("T1", "T2", "T3", "T4"):
            observed = read(directory / f"run-{seed}" / (family + ".json"))
            for c, d, e, w, i, code, *extra in observed["rows"]:
                cell = (family, c, d, e, w, i)
                check(
                    cell not in grid and (code == 0) == (extra[0] == "ok"),
                    "inconsistent paired row",
                )
                grid[cell] = int(code != 0)
        check(len(grid) == 640, "paired count")
        tables.append(grid)
    if report["status"] == "BLOCKED_INTERPRETATION":
        check(report["instability"], "unexplained block")
        return {"status": report["status"]}
    check(tables[0] == tables[1], "acquisitions differ")
    presentations = set()
    for case in report["cases"]:
        key, idx, w = [case[k] for k in ("family", "pair", "operation")]
        presentations.add((key, idx, w))
        bits = []
        for s in SWITCHES:
            c, d, e = map(int, s)
            trials = {p[key, idx + c, d, e, w, i] for p in tables for i in range(5)}
            check(len(trials) == 1, "transfer instability")
            bits.append(str(trials.pop()))
        signature = "".join(bits)
        target = {"00001111": "x", "00110011": "y"}.get(signature, "unknown")
        check(
            signature == case["signature"] and target == case["truth"],
            "incorrect paired contrast",
        )
    check(len(report["cases"]) == len(presentations) == 24, "missing transfer table")
    checks = 0
    for name, analysis in report["methods"].items():
        for j, orientation in enumerate(("canonical", "swapped")):
            for family in ("all", "T1", "T2", "T3", "T4"):
                selected = [
                    r
                    for r in report["cases"]
                    if family == "all" or r["family"] == family
                ]
                rows = [(r["truth"], r["predictions"][name][j]) for r in selected]
                pairs = [
                    (a, b["label"] if b["label"] in PAIRS else "unknown")
                    for a, b in rows
                ]
                count = analysis[orientation]
                result = (
                    count["total"] if family == "all" else count["families"][family]
                )
                right = sum(a == b for a, b in pairs)
                true_single = sum(a in PAIRS for a, _ in pairs)
                correct = sum(a in PAIRS and b == a for a, b in pairs)
                guessed = sum(b in PAIRS for _, b in pairs)
                errors = sum(b in PAIRS and a not in PAIRS for a, b in pairs)
                wrong = guessed - correct - errors
                expected = {
                    "accuracy": (right, len(rows)),
                    "claim_precision": (correct, guessed),
                    "single_recall": (correct, true_single),
                    "false_single": (errors, len(rows) - true_single),
                    "wrong_side": (wrong, true_single),
                    "complete_evidence": (
                        sum(
                            len(set(row["cells"])) == 8 and row["label"] in PAIRS
                            for _, row in rows
                        ),
                        guessed,
                    ),
                }
                check(
                    sum(len(set(row["cells"])) for _, row in rows)
                    == result["cell_queries"],
                    "paired queries",
                )
                for k, (n, d) in expected.items():
                    check(
                        result[k] == dict(n=n, d=d, value=n / d if d else None),
                        "paired metric " + k,
                    )
                    checks += 1
    return dict(tables=len(presentations), trial_processes=1280, rates_checked=checks)


def analyze(directory, paired):
    inventory = read(Path(__file__).resolve().parents[2] / "radar_v2/inputs.json")
    keys = sorted(
        k for k, v in inventory["families"].items() if v["panel"] == "compatibility"
    )
    report = read(directory / "report.json")
    result = {"paired": transfer(paired)}
    for seed in SEEDS:
        sub = directory / f"replay-{seed}"
        rows = read(sub / "deck.json")
        panel = report["acquisitions"][str(seed)]
        meta = metadata(rows, keys, inventory, seed)
        check(meta == panel["metadata"], "metadata score or permutation results differ")
        entries = {k: physical(directory, k, seed) for k in keys}
        audits = {}
        for path in sorted(sub.glob("*.json.gz")):
            doc = json.loads(gzip.decompress(path.read_bytes()))
            key = doc["policy"]
            review = routing_report(rows, doc, entries, keys, seed)
            official = panel["compatibility"]["policies"][key]["metrics"][
                "eligible_routing"
            ]
            check(
                (review["eligible"], review["right"]) == (official["d"], official["n"]),
                "route denominator",
            )
            audits[key] = review
        result[str(seed)] = dict(
            routes=audits, metadata_permutations_checked=len(meta["null_hit_counts"])
        )
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("transfer", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    data = analyze(args.directory, args.transfer)
    if args.write:
        with args.output.open("x") as file:
            file.write(json.dumps(data, sort_keys=True, indent=2) + "\n")
    check(data == read(args.output), "amended review")
    print("Independent routing, metadata and transfer review passed")
