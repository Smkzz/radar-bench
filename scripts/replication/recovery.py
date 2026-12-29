"""Finite rerun of an observed single-switch recovery rule."""

from __future__ import annotations

import argparse
from collections import Counter
import itertools
import json
import math
from pathlib import Path

from scripts.replication.interventions import SEEDS, SWITCHES, WORKLOADS, read, check

NEIGHBORS = {"client": "011", "dependency": "101", "context": "110"}


def investigate(observe):
    if not observe("111"):
        return False, []
    return True, [name for name, cell in NEIGHBORS.items() if not observe(cell)]


def classify(first, second):
    seen = []

    def observe(key):
        seen.append(key)
        return first[key]

    failed, suggested = investigate(observe)
    deployment = second["111"]
    passing = [s for s in SWITCHES if not second[s]]
    best = min((s.count("0") for s in passing), default=None)
    confirmed = [
        name
        for index, name in enumerate(NEIGHBORS)
        if deployment
        and any(cell.count("0") == 1 and cell[index] == "0" for cell in passing)
    ]
    invariant = any(all(second[s] == int(s[j]) for s in SWITCHES) for j in (0, 1))
    return dict(
        queried=seen,
        first_failed=failed,
        first_reversions=suggested,
        deployed_failure=bool(deployment),
        confirmed=confirmed,
        second_reference_pass=not second["000"],
        minimum_reversions=best,
        reproduced=bool(failed) == bool(deployment) and suggested == confirmed,
        invariant=invariant,
        changed_between_runs=first != second,
    )


def group(pairs, omitted):
    rows = {}
    mixed = []
    for name, (u, v) in pairs.items():
        check(
            set(u) == set(v) == set(SWITCHES)
            and all(
                len(vals) == 5 and set(vals) <= {0, 1}
                for cells in (u, v)
                for vals in cells.values()
            ),
            "incomplete recovery table",
        )
        if any(len(set(vals)) != 1 for cells in (u, v) for vals in cells.values()):
            mixed.append(name)
            continue
        rows[name] = classify(
            *[{s: vals[0] for s, vals in tab.items()} for tab in (u, v)]
        )
    current = [r for r in rows.values() if r["deployed_failure"]]
    code = [
        r
        for r in current
        if any(name in r["confirmed"] for name in ("client", "dependency"))
    ]
    return dict(
        tables=len(rows),
        omitted_intermittent=omitted,
        mixed=sorted(mixed),
        nonrepeating=[k for k, v in rows.items() if v["changed_between_runs"]],
        first_queries=sum(len(r["queried"]) for r in rows.values()),
        reproduced=sum(r["reproduced"] for r in rows.values()),
        failures=len(current),
        failed_after_reference_pass=sum(r["second_reference_pass"] for r in current),
        single_reversion_counts=dict(
            Counter(str(len(r["confirmed"])) for r in current)
        ),
        minimum_reversions=dict(
            Counter(
                "no_pass"
                if r["minimum_reversions"] is None
                else str(r["minimum_reversions"])
                for r in current
            )
        ),
        context_reversion=sum("context" in r["confirmed"] for r in current),
        code_reversion=len(code),
        code_reversion_without_invariant=sum(not r["invariant"] for r in code),
        cases=rows,
    )


def main_panel(folder, panel, challenge):
    inventory = read(Path(__file__).resolve().parents[2] / "radar_v2/inputs.json")
    pairs = {}
    omitted = 0
    for key, item in inventory["families"].items():
        if item["panel"] != panel:
            continue
        raw = [read(folder / f"run-{seed}" / (key + ".json"))["rows"] for seed in SEEDS]
        for w in WORKLOADS[10:] if challenge else WORKLOADS[:10]:
            if w == "w08":
                omitted += 1
                continue
            pairs[key + "/" + w] = [
                {
                    s: [int(row[3] != 0) for row in rows if row[:2] == [w, s]]
                    for s in SWITCHES
                }
                for rows in raw
            ]
    return group(pairs, omitted)


def transfer(folder):
    pairs = {}
    for key in ("T1", "T2", "T3", "T4"):
        raw = [read(folder / f"run-{seed}" / (key + ".json"))["rows"] for seed in SEEDS]
        for level, w in itertools.product(range(3), range(2)):
            grids = []
            for rows in raw:
                table = {}
                for s in SWITCHES:
                    c, d, e = map(int, s)
                    table[s] = [
                        int(r[5] != 0) for r in rows if r[:4] == [level + c, d, e, w]
                    ]
                grids.append(table)
            pairs[f"{key}/{level}/{w}"] = grids
    return group(pairs, 0)


def result(directory, paired):
    out = {
        panel + ("_challenge" if stress else "_core"): main_panel(
            directory, panel, stress
        )
        for panel in ("compatibility", "historical")
        for stress in (False, True)
    }
    out["paired"] = transfer(paired)
    return dict(
        main_status=read(directory / "report.json")["status"],
        paired_status=read(paired / "transfer.json")["status"],
        groups=out,
        one_cell_sensitivity={
            "miss_1_percent_in_five": 0.99**5,
            "repeats_for_95_percent": math.ceil(math.log(0.05) / math.log(0.99)),
        },
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("paired", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    data = result(args.directory, args.paired)
    if args.write:
        with args.output.open("x") as stream:
            stream.write(json.dumps(data, sort_keys=True, indent=2) + "\n")
    check(read(args.output) == data, "recovery rescore")
    print("Recovery rescore passed")
