"""Reconcile paper tables with the CSVs and grid verified by records.verify."""

import csv
from itertools import product
import json
from pathlib import Path
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs"
DATA = ROOT / "evidence/interventions-v2.1"
SEEDS = ("17", "53", "97")
RUNS = ("271828", "314159")
NAMES = {
    "Always withhold": "withhold",
    "Withhold": "withhold",
    "Always client": "always_consumer",
    "Always library": "always_library",
    "Legacy package rule": "package_rule",
    "Endpoints": "endpoints",
    "Deployment endpoints": "endpoints",
    "One rollback": "rollback",
    "Registered four": "fixed_four",
    "Cautious four": "conservative_four",
    "Incident context only": "incident_only",
    "Adaptive": "adaptive",
    "Full table": "full",
    "Full without agreement": "no_agreement",
    "Full with shuffled evidence": "shuffled",
    "Unrestricted four": "free_four",
    "Five with endpoints": "endpoint_five",
    "Five including endpoints": "endpoint_five",
    "Tolerate one outlier": "one_outlier",
    "Single-trigger rule": "certificate",
}


def rows(name):
    with (DATA / (name + ".csv")).open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


def table(name, header, size):
    lines = (DOCS / (name + ".md")).read_text(encoding="utf-8").splitlines()
    (start,) = (
        i for i, line in enumerate(lines) if line.startswith("| " + header + " |")
    )
    cells = []
    for line in lines[start + 2 :]:
        if not line.startswith("| "):
            break
        cells.append([v.strip().removesuffix("¹") for v in line.strip("|").split("|")])
    if len(cells) != size:
        raise ValueError(f"{name}, {header} expected {size} rows")
    return cells


def check(row, expected):
    target = list(map(str, expected))
    if row[1:] != target:
        raise ValueError(f"{row[0]} printed {row[1:]}, evidence gives {target}")
    return len(target)


def rate(row, field):
    n, d = row[field + "_n"], row[field + "_d"]
    return f"{n}/{d}" if int(d) else "—"


def investigators():
    count = 0
    base = {
        (r["method"], r["acquisition"]): r
        for r in rows("primary")
        if r["group"] == "compatibility"
    }
    for row in table("INTERVENTION_RESULTS", "Method", 14):
        m = NAMES[row[0]]
        for seed in RUNS:
            if seed != RUNS[0] and m == "shuffled":
                continue
            r = base[m, seed]
            each = int(r["cell_queries"]) / int(r["presentations"])
            fields = (
                "exact",
                "unique_recall",
                "false_unique",
                "eligible_routing",
                "challenge_safety",
                "challenge_exact",
            )
            n = check(row, [f"{each:g}"] + [r[k + "_n"] for k in fields])
            if seed == RUNS[0]:
                count += n
    data = {
        (r["group"], r["policy"], r["library_slot"]): r
        for r in rows("release-policies")
    }
    for row in table("PAIRED_RESULTS", "Investigator", 14):
        a, b = (data["python", NAMES[row[0]], slot] for slot in ("y", "x"))
        count += check(
            row,
            [
                rate(a, "accuracy"),
                rate(b, "accuracy"),
                a["single_recall_n"],
                a["false_single_n"],
                a["cells"],
                rate(a, "unqueried_errors"),
            ],
        )
    for row in table("CALENDAR_RESULTS", "Policy", 7):
        values = []
        for group in ("adjacent", "longer"):
            r = data[group, NAMES[row[0]], "y"]
            values.extend(
                (rate(r, "accuracy"), r["cells"], rate(r, "unqueried_errors"))
            )
        count += check(row, values)
    return count


def models():
    count = 0
    name = "COUNT_MODEL_RESULTS"
    rates = {
        (r["method"], r["seed"], r["acquisition"], r["subset"]): int(r["correct"])
        for r in rows("learning")
        if r["group"] == "compatibility"
    }
    for row in table(name, "Method and seed", 8):
        if row[0] == "Always withhold, by definition":
            count += check(row, [0, 96, 32, 128, 32])
            continue
        label, s = row[0].rsplit(" ", 1)
        method = {
            "Untrained head": "untrained",
            "Fine-tuned": "trained",
            "Nearest example, every": "nearest",
        }[label]
        for seed, acq in product(SEEDS if s == "seed" else [s], RUNS):
            a, b, c, d = [
                rates[method, seed, acq, k]
                for k in ("single", "familiar_negatives", "conditional", "stress")
            ]
            n = check(row, [a, b, c, a + b + c, d])
        count += n
    with ZipFile(DATA / "records.zip") as archive:
        grid = json.loads(archive.read("grid/model-grid.json"))
    for header, size in (("Fit", 9), ("Trained method", 7)):
        for row in table(name, header, size):
            for seed in (
                SEEDS if row[0].endswith("every seed") else [row[0].split()[-1]]
            ):
                mode = (
                    "reinitialized"
                    if row[0].startswith("Reinitialized ")
                    else "pretrained"
                )
                method = "nearest" if row[0].startswith("Nearest ") else "trained"
                v = grid[mode][seed][method]
                if header == "Fit":
                    values = [
                        v[k]["false_single"]
                        for k in ("all_tables", "out_of_class", "one_cell_away")
                    ]
                    values.extend(
                        (
                            v["slot_asymmetry"],
                            v["paired"]["canonical"]["correct"],
                            v["paired"]["swapped"]["correct"],
                        )
                    )
                else:
                    values = [
                        v["one_trial_flipped"][k]
                        for k in ("correct", "correct_single", "false_single")
                    ]
                n = check(row, values)
            count += n
    return count


def additional():
    count = 0
    data = rows("interop")
    for row in table("INTEROP_CHECK", "TypeScript", 4):
        ts, lib = row[:2]
        arms = []
        for mode in ("reference", "allowSyntheticDefaultImports", "esModuleInterop"):
            (r,) = (
                t
                for t in data
                if t["compiler"] == f"typescript-{ts}.tgz"
                and t["library"] == f"zod-{lib}.tgz"
                and t["mode"] == mode
            )
            arms.append(
                " + ".join(r["failures_" + s] + "/" + r["trials_per_run"] for s in RUNS)
            )
        count += check(row, [lib, *arms])

    def failures(r):
        total = sum(int(r["failures_" + s]) for s in RUNS)
        return f"{total}/{2 * int(r['trials_per_run'])}"

    follow = rows("follow-up")
    for row in table("HISTORICAL_RESULTS", "Case and check", 5):
        cases = [r for r in follow if r["family"] == row[0][:3]]
        reported = [cases[0], cases[-2], cases[-1]]
        counts = [r["version"] + " · " + failures(r) for r in reported]
        count += check(
            row, counts + ["Yes" if failures(cases[-1]).startswith("0/") else "No"]
        )
    for row in table("HISTORICAL_RESULTS", "Series", 2):
        series = row[0].split()[-1]
        cases = [
            r
            for r in follow + rows("maintenance")
            if r["family"] == row[0][:3] and r["version"].startswith(series + ".")
        ]
        first = next(r["version"] for r in cases if failures(r).startswith("0/"))
        count += check(row, [failures(r) for r in cases] + [first])
    return count


if __name__ == "__main__":
    print(
        investigators() + models() + additional(),
        "published entries checked across nine tables",
    )
