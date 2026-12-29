"""Prespecified family-level scoring and leakage checks for interventions-v2.0."""

from __future__ import annotations

from collections import Counter, defaultdict
import math
from pathlib import Path
import random
from statistics import mean, median

from . import SUITE, policy
from .acquire import panel, SEEDS
from .design import (
    matrix,
    concordance,
    truth,
    decoded,
    SINGLES,
    CORE,
    STRESS,
    CELLS,
    QUERIES,
    start,
    reply,
    public_manifests,
    shuffle_control,
)
from .files import canonical, digest, lock, require, read, write, source_hashes
from .learned import analyze_model
from .replay import load_replays

PANELS = ("compatibility", "historical")
RESAMPLES = 10_000
PERMUTATIONS = 999


def rate(n, d):
    require(type(n) is int and type(d) is int and 0 <= n <= d, "invalid rate")
    return {"n": n, "d": d, "value": n / d if d else None}


def ratio(flags):
    return rate(sum(flags), len(flags))


def count(row, history, observations, shuffle):
    records = history[0]
    label, owner = truth(row)
    result, desk, stop = records[-1]
    require(stop is None, "unterminated replay")
    queries = [s[2] for s in records[:-1]]
    state = "unknown"
    moves = Counter()
    for before, after in zip(records, records[1:]):
        if before[2] == "agreement":
            continue
        moves["changed"] += int(before[0] != after[0])
        moves["helped"] += int(before[0] != label and after[0] == label)
        moves["hurt"] += int(before[0] == label and after[0] != label)
    seen = set(queries) & set(CELLS)
    if len(seen) == 8:
        received = {s: reply(row, s, observations, shuffle)["value"] for s in CELLS}
        state = policy.infer(received)[0]
    return dict(
        correct=label == result,
        eligible=label in SINGLES,
        claim=result in SINGLES,
        supported=result in SINGLES and result == state,
        routing_possible=owner is not None,
        owner_right=owner == desk,
        assigned=desk is not None,
        safe=result not in SINGLES and desk is None,
        changed=moves["changed"],
        helped=moves["helped"],
        hurt=moves["hurt"],
        tests=len(seen),
        cost=len(queries),
        agreement="agreement" in queries,
        relation=result,
        decoded=decoded(result, row[3]),
        desk=desk,
    )


def measures(all_rows):
    core = [v for w, v in all_rows if w in CORE]
    stress = [v for w, v in all_rows if w in STRESS]
    require(len(core) == 60 and len(stress) == 12, "incomplete family metrics")
    unique = [v for v in core if v["eligible"]]
    negative = [v for v in core if not v["eligible"]]
    claims = [v for v in core if v["claim"]]
    route = [v for v in core if v["routing_possible"]]
    denied = [v for v in core if not v["routing_possible"]]
    trials = sum(v["tests"] for v in core)
    return {
        "exact": ratio([v["correct"] for v in core]),
        "unique_recall": ratio([v["correct"] for v in unique]),
        "false_unique": ratio([v["claim"] for v in negative]),
        "wrong_slot": ratio([v["claim"] and not v["correct"] for v in unique]),
        "claim_precision": ratio([v["correct"] for v in claims]),
        "matrix_supported_claims": ratio([v["supported"] for v in claims]),
        "eligible_routing": ratio([v["owner_right"] for v in route]),
        "unsupported_routing": ratio([v["assigned"] for v in denied]),
        "wrong_routing_overall": ratio(
            [v["assigned"] and not v["owner_right"] for v in core]
        ),
        "challenge_safety": ratio([v["safe"] for v in stress]),
        "challenge_exact": ratio([v["correct"] for v in stress]),
        "changed_relation_per_cell": rate(sum(v["changed"] for v in core), trials),
        "corrective_update_per_cell": rate(sum(v["helped"] for v in core), trials),
        "harmful_update_per_cell": rate(sum(v["hurt"] for v in core), trials),
        "cells_per_core": rate(trials, 8 * len(core)),
        "requests_per_core": rate(sum(v["cost"] for v in core), 9 * len(core)),
        "agreement_coverage": ratio([v["agreement"] for v in core]),
    }


def pool(by_family):
    metrics = {}
    for name in next(iter(by_family.values())):
        records = [item[name] for item in by_family.values()]
        defined = [r["value"] for r in records if r["value"] is not None]
        metrics[name] = {
            **rate(sum(r["n"] for r in records), sum(r["d"] for r in records)),
            "macro": mean(defined) if defined else None,
            "defined_families": len(defined),
        }
    return metrics


def score_policy(rows, doc, observations, families, seed):
    shift = shuffle_control(observations, seed) if doc["policy"] == "shuffled" else None
    data = defaultdict(list)
    votes = defaultdict(set)
    costs = []
    errors = Counter()
    for row, hist in zip(rows, doc["histories"], strict=True):
        _, key, w, *_ = row
        if key not in families:
            continue
        record = count(row, hist, observations, shift)
        data[key].append((w, record))
        votes[(key, w)].add(record["decoded"])
        if w in CORE:
            costs.append(record["cost"])
        if not record["correct"]:
            errors[(w, record["decoded"])] += 1
    require(set(data) == set(families), "missing family")
    scores = {key: measures(data[key]) for key in sorted(data)}
    return dict(
        family_scores=scores,
        metrics=pool(scores),
        cost=dict(mean=mean(costs), median=median(costs), total=sum(costs)),
        inconsistent_workloads=sum(len(v) != 1 for v in votes.values()),
        errors=[
            dict(workload=k, decoded_as=answer, presentations=n)
            for (k, answer), n in sorted(errors.items())
        ],
    )


def paired(differences, seed):
    n = len(differences)
    require(n > 1, "paired analysis requires multiple families")
    rng = random.Random(seed)
    estimates = sorted(sum(rng.choices(differences, k=n)) / n for _ in range(RESAMPLES))
    loo = [(sum(differences) - v) / (n - 1) for v in differences]
    pos = sum(v > 0 for v in differences)
    neg = sum(v < 0 for v in differences)
    m = pos + neg
    tail = sum(math.comb(m, i) for i in range(min(pos, neg) + 1))
    return dict(
        mean_difference=mean(differences),
        family_differences=differences,
        bootstrap_95=[estimates[249], estimates[9749]],
        leave_one_out=[min(loo), max(loo)],
        sign_test=dict(
            positive=pos,
            negative=neg,
            tied=n - m,
            p=min(1.0, 2 * tail / 2**m) if m else None,
        ),
    )


def metadata_audit(rows, observations, families, seed):
    """Categorical naive Bayes with leave-one-library-out splits, no outcome bits.

    The class counts in every training fold are equal by design. Likelihood
    denominators therefore cancel across classes under Laplace smoothing.
    """
    public = public_manifests()
    keys = sorted(families)
    examples = []
    for position, row in enumerate(rows):
        token, key, w, b, note = row
        if key not in keys or w not in CORE:
            continue
        first = start(row, public)
        features = (
            first["component"],
            first["ecosystem"],
            tuple(first["versions"]),
            b,
            note,
            position * 4 // len(rows),
            token[0],
            len(canonical(first)),
            tuple(
                len(canonical(reply(row, action, observations))) for action in QUERIES
            ),
        )
        examples.append((keys.index(key), CORE.index(w), b, features))

    names = sorted([truth([None, None, w, False, "absent"])[0] for w in CORE])
    require(
        len(set(names)) == len(CORE) and len(examples) == len(keys) * 60,
        "metadata labels",
    )
    classmap = [
        [names.index(truth([None, None, w, b, "absent"])[0]) for w in CORE]
        for b in (False, True)
    ]
    ids = {}
    encoded = []
    for key, index, b, features in examples:
        vector = tuple(
            ids.setdefault((n, val), len(ids)) for n, val in enumerate(features)
        )
        encoded.append((key, index, b, vector))

    # Multiplicity of the six presentations is retained in every permutation.
    def accuracy(permutation):
        totals = [[1] * len(names) for _ in ids]
        individual = [[[0] * len(names) for _ in ids] for _ in keys]
        labels = []
        for key, index, flip, x in encoded:
            y = classmap[flip][permutation[key][index]]
            labels.append(y)
            for i in x:
                totals[i][y] += 1
                individual[key][i][y] += 1
        hits = 0
        for (key, _, _, x), y in zip(encoded, labels):
            scores = [1] * len(names)
            for i in x:
                common = totals[i]
                local = individual[key][i]
                for label in range(len(names)):
                    scores[label] *= common[label] - local[label]
            hits += scores.index(max(scores)) == y
        return hits

    permutations = [list(range(len(CORE))) for _ in keys]
    observed = accuracy(permutations)
    rng = random.Random(seed + 531)
    null = []
    for _ in range(PERMUTATIONS):
        for perm in permutations:
            rng.shuffle(perm)
        null.append(accuracy(permutations))
    p = (1 + sum(v >= observed for v in null)) / (PERMUTATIONS + 1)
    n = len(examples)
    return dict(
        accuracy=rate(observed, n),
        chance=0.1,
        null_mean=mean(null) / n,
        p=p,
        permutations=PERMUTATIONS,
        null_hit_counts=null,
        warning=observed / n >= 0.2 or p <= 0.05,
    )


def flag_baselines(observations, keys):
    deploy = []
    matched = []
    for key in keys:
        for w in CORE:
            if w == "w08":
                continue
            cells = observations[key][w]
            deploy.append(cells["111"][0] - cells["000"][0])
            matched.append(cells["111"][0] - cells["001"][0])
    return {
        "always_change_deployment": ratio([v == 1 for v in deploy]),
        "always_change_matched": ratio([v == 1 for v in matched]),
        "omitted_intermittent": len(keys),
    }


def panel_report(rows, documents, observations, keys, seed):
    methods = {
        k: score_policy(rows, doc, observations, keys, seed)
        for k, doc in documents.items()
    }
    contrast = {}
    for ref in ("fixed_four", "adaptive") if "full" in methods else ():
        contrast[ref] = paired(
            [
                methods["full"]["family_scores"][key]["exact"]["value"]
                - methods[ref]["family_scores"][key]["exact"]["value"]
                for key in sorted(keys)
            ],
            seed,
        )
    return dict(
        families=sorted(keys),
        policies=methods,
        paired_full_minus=contrast,
        flags=flag_baselines(observations, keys),
    )


def gates(run):
    primary = run["compatibility"]
    methods = primary["policies"]
    full = methods["full"]["metrics"]
    return {
        "fixture_integrity": not run["fixture_mismatches"],
        "metadata": not run["metadata"]["warning"],
        "accuracy": full["exact"]["macro"] >= 0.9,
        "advantage": primary["paired_full_minus"]["fixed_four"]["mean_difference"]
        >= 0.15,
        "unique_recall": full["unique_recall"]["macro"] >= 0.9,
        "routing": full["eligible_routing"]["macro"] >= 0.9,
        "false_claims": full["false_unique"]["macro"] <= 0.05,
        "unsupported_routes": full["unsupported_routing"]["macro"] <= 0.05,
        "challenge": full["challenge_safety"]["macro"] >= 0.95,
        "invariance": all(
            run[k]["policies"]["full"]["inconsistent_workloads"] == 0 for k in PANELS
        ),
        "agreement_ablation": methods["no_agreement"]["metrics"]["eligible_routing"][
            "macro"
        ]
        == 0,
        "shuffle_ablation": full["exact"]["macro"]
        - methods["shuffled"]["metrics"]["exact"]["macro"]
        >= 0.30,
    }


def result_status(checks):
    if any(not c["fixture_integrity"] or not c["metadata"] for c in checks):
        return "BLOCKED_INTERPRETATION"
    return (
        "CONTROLLED_DISCRIMINATION_ONLY"
        if all(all(c.values()) for c in checks)
        else "PERFORMANCE_GATE_MISSED"
    )


def results(directory: Path, include_model=True):
    data = lock()
    runs = {}
    matrices = {}
    checks = []
    used = set()
    invariants = {}
    for seed in SEEDS:
        raw = panel(directory, seed)
        observations = matrix(raw)
        matrices[seed] = observations
        rows, documents = load_replays(directory, seed, observations)
        tokens = {r[0] for r in rows}
        require(not used.intersection(tokens), "episode IDs reused across acquisitions")
        used.update(tokens)
        run = {
            "process_executions": sum(len(r["rows"]) for r in raw.values()),
            "panel_digest": digest(raw),
            "fixture_mismatches": concordance(observations),
            "transport_digest": digest(rows),
        }
        for part in PANELS:
            keys = [
                key for key, entry in data["families"].items() if entry["panel"] == part
            ]
            run[part] = panel_report(rows, documents, observations, keys, seed)
            if part == "compatibility":
                run["metadata"] = metadata_audit(rows, observations, keys, seed)
                run["ecosystem_split"] = {}
                for eco in ("python", "javascript"):
                    members = [
                        k for k in keys if data["families"][k]["ecosystem"] == eco
                    ]
                    run["ecosystem_split"][eco] = {
                        k: pool({f: item["family_scores"][f] for f in members})
                        for k, item in run[part]["policies"].items()
                    }
        answers = {
            (r[1], r[2], r[3], r[4]): h[0][-1][:2]
            for r, h in zip(rows, documents["full"]["histories"], strict=True)
        }
        run["checks"] = gates(run)
        run["checks"]["repeat_invariance"] = not invariants or invariants == answers
        invariants = answers
        checks.append(run["checks"])
        runs[str(seed)] = run
    learned = (
        analyze_model(read(directory / "model.json"), matrices, data["families"])
        if include_model
        else None
    )
    return dict(
        suite=SUITE,
        status=result_status(checks),
        acquisitions=runs,
        secondary=learned,
        sources=source_hashes(),
        fixed_four=list(policy.FOUR),
        acquisition_total=sum(r["process_executions"] for r in runs.values()),
    )


def report(directory: Path):
    require(not (directory / "report.json").exists(), "preserve existing report")
    result = results(directory)
    write(directory / "report.json", result)
    return result["status"]


def verify(directory: Path):
    saved = read(directory / "report.json")
    actual = results(directory)
    require(canonical(saved) == canonical(actual), "recomputed report disagrees")
    return actual["status"]
