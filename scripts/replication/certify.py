"""Cost and open-class checks for the narrow single-trigger decision."""

from __future__ import annotations

import argparse
from collections import Counter
from functools import lru_cache
import itertools
from pathlib import Path

from radar_v2 import acquire, analysis, design, replay
from radar_v2.files import read, write, lock, require, canonical
from scripts.replication import certificate, design_bounds

X = tuple(int(s[0]) for s in design.CELLS)
Y = tuple(int(s[1]) for s in design.CELLS)


@lru_cache(maxsize=None)
def shortest_tree(state):
    """Minimum total cell reads across all binary completions of a partial table."""
    unknown = [i for i, v in enumerate(state) if v is None]
    possible = [
        b for b in (X, Y) if all(v is None or v == b[i] for i, v in enumerate(state))
    ]
    if not unknown or not possible:
        return 0
    return (1 << len(unknown)) + min(
        sum(shortest_tree((*state[:i], bit, *state[i + 1 :])) for bit in (0, 1))
        for i in unknown
    )


def trace(cells):
    observed = {}
    while True:
        decision, query = certificate.next_step(observed)
        if query is None:
            return decision, list(observed)
        require(query not in observed, "duplicate certificate action")
        observed[query] = cells[query]


def open_class():
    """Exhaustive finite test. Uniform weighting is not an incident prior."""
    total = 0
    near = Counter()
    bad = Counter()
    costs = Counter()
    for bits in itertools.product((0, 1), repeat=8):
        cells = {s: [bit] * 5 for s, bit in zip(design.CELLS, bits, strict=True)}
        target = "x" if bits == X else "y" if bits == Y else "unknown"
        decision, queries = trace(cells)
        require(decision == target, "incorrect single certificate")
        total += len(queries)
        costs[str(len(queries))] += 1
        distance = min(
            sum(a != b for a, b in zip(bits, p, strict=True)) for p in (X, Y)
        )
        if distance == 1:
            for name in (
                "endpoints",
                "fixed_four",
                "conservative_four",
                "adaptive",
                "free_four",
                "endpoint_five",
                "full",
                "certificate",
            ):
                answer = (
                    decision
                    if name == "certificate"
                    else design_bounds.classify(name, cells)
                )
                near[name] += 1
                bad[name] += int(answer in ("x", "y"))
    shortest = shortest_tree((None,) * 8)
    require(shortest == total, "certificate differs from optimum for uniform tables")
    return dict(
        binary_tables=256,
        optimum_total=shortest,
        observed_total=total,
        uniform_mean=total / 256,
        cost_distribution=dict(costs),
        nearest_nonsingles={k: dict(n=bad[k], d=v) for k, v in near.items()},
    )


def summarize(rows, logs, keys):
    counts = Counter()
    cost = Counter()
    for row, hist in zip(rows, logs, strict=True):
        if row[1] not in keys:
            continue
        records = hist[0]
        guess, desk, stop = records[-1]
        answer, expected = design.truth(row)
        gold = answer if answer in design.SINGLES else "unknown"
        require(stop is None, "unterminated decision")
        core = row[2] in design.CORE
        group = "core" if core else "challenge"
        queries = [v[2] for v in records[:-1] if v[2] != "agreement"]
        counts[group + "_presentations"] += 1
        counts[group + "_three_way_correct"] += int(gold == guess)
        counts[group + "_cells"] += len(queries)
        counts[group + "_false_singles"] += int(
            guess in design.SINGLES and gold == "unknown"
        )
        counts[group + "_wrong_route"] += int(desk is not None and desk != expected)
        if core:
            cost[str(len(queries))] += 1
            counts["singles"] += int(gold != "unknown")
            counts["correct_singles"] += int(gold != "unknown" and gold == guess)
            counts["eligible_routes"] += int(expected is not None)
            counts["correct_routes"] += int(expected is not None and desk == expected)
            counts["all_requests"] += len(records) - 1
    return dict(
        **counts,
        core_cell_cost_distribution=dict(cost),
        mean_core_cells=counts["core_cells"] / counts["core_presentations"],
    )


def analyze(directory, output, execute=False):
    data = lock()
    study = {"bounds": open_class()}
    script = Path(certificate.__file__).read_text()
    command = ["python", "-I", "-B", "-u", "-c", script]
    for seed in acquire.SEEDS:
        mat = design.matrix(acquire.panel(directory, seed))
        rows = read(directory / f"replay-{seed}" / "deck.json")
        design.validate_deck(rows, mat)
        dest = output / f"certificate-{seed}.json.gz"
        if execute:
            replay.replay(
                directory, seed, external=(data["runner_image"], command), path=dest
            )
        doc = replay.verify_policy(replay.unpack(dest), "external", rows, mat, seed)
        require(
            doc["command"] == command and doc["image"] == data["runner_image"],
            "certificate program drift",
        )
        for r, history in zip(rows, doc["histories"], strict=True):
            cells = {s: design.reply(r, s, mat)["value"] for s in design.CELLS}
            guess, choices = trace(cells)
            if guess != "unknown":
                choices.append("agreement")
            require(
                [v[2] for v in history[0]] == [*choices, None], "certificate actions"
            )
            desk = (design.agreement(r[-1]) or {}).get(guess)
            require(history[0][-1] == [guess, desk, None], "certificate terminal")
        study[str(seed)] = {
            part: summarize(
                rows,
                doc["histories"],
                [k for k, v in data["families"].items() if v["panel"] == part],
            )
            for part in analysis.PANELS
        }
    return study


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--execute", action="store_true")
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    file = args.output / "certificate.json"
    value = analyze(args.directory, args.output, args.execute)
    if args.execute:
        write(file, value)
    require(canonical(read(file)) == canonical(value), "incorrect certificate report")
    print("Certificate checks passed")


if __name__ == "__main__":
    main()
