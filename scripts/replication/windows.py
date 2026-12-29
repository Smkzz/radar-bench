"""Independent, standard-library checks of both measured-release panels."""

from __future__ import annotations

from collections import Counter, defaultdict
from itertools import product
from pathlib import Path
import json

# Only the fixed definitions and raw diagnostics are shared with the scorers.
SEEDS = (271828, 314159)
AXES = tuple(format(i, "03b") for i in range(8))
TEMPLATES = {
    "x": "00001111",
    "y": "00110011",
    "joint": "00000011",
    "either": "00111111",
    "context": "01010101",
    "x_context": "00000101",
    "y_context": "00010001",
    "persistent": "11111111",
    "clear": "00000000",
}
SOLE = {"00001111": "x", "00110011": "y"}


def require(ok, why):
    if not ok:
        raise ValueError(why)


def read(path):
    return json.loads(path.read_bytes())


def check_case(row, signature):
    truth = SOLE.get(signature, "unknown")
    require(row["truth"] == truth and row["signature"] == signature, "reported target")
    diffs = [
        [int(signature[i + step]) - int(signature[i]) for i in range(8) if not i & step]
        for step in (4, 2, 1)
    ]
    require(diffs == row["effects"], "within-stratum differences")
    for pair in row["predictions"].values():
        require(len(pair) == 2, "missing swapped view")
        for guess in pair:
            seen = set(guess["cells"])
            require(
                len(guess["cells"]) == len(seen) and seen <= set(AXES), "physical query"
            )
            missing = [s for s in AXES if s not in seen]
            forecast = TEMPLATES.get(guess["label"])
            errors = (
                []
                if forecast is None
                else [s for i, s in enumerate(AXES) if signature[i] != forecast[i]]
            )
            claim = guess["label"] in ("x", "y")
            require(
                (forecast is not None) == guess["prediction"]
                and errors == guess["missed_cells"]
                and guess["unqueried"] == missing
                and [s for s in errors if s not in seen] == guess["missed_unqueried"]
                and guess["claim"] == claim
                and guess["complete"] == (claim and len(seen) == 8)
                and guess["correct"]
                == ((guess["label"] if claim else "unknown") == truth),
                "case forecast or decision",
            )
    return truth


def check_metrics(rows, methods, calendar):
    count = 0
    for name, method in methods.items():
        labels = [tuple(p["label"] for p in r["predictions"][name]) for r in rows]
        changed = sum(a != b for a, b in labels)
        assigned = sum(
            (a if a in ("x", "y") else None) != (b if b in ("x", "y") else None)
            for a, b in labels
        )
        require(
            method["inconsistent_relation" if calendar else "slot_inconsistencies"]
            == changed
            and method[
                "inconsistent_claim" if calendar else "attribution_inconsistencies"
            ]
            == assigned,
            "order sensitivity",
        )
        for j, key in enumerate(("canonical", "swapped")):
            val = method[key] if calendar else method[key]["total"]
            answers = [r["predictions"][name][j] for r in rows]
            singles = hits = claims = wrong = fp = 0
            for r, g in zip(rows, answers, strict=True):
                y = SOLE.get(r["signature"])
                pred = g["label"] if g["label"] in ("x", "y") else None
                singles += y is not None
                claims += pred is not None
                hits += pred is not None and pred == y
                wrong += pred is not None and y is not None and pred != y
                fp += pred is not None and y is None
            complete = sum(g["complete"] for g in answers)
            made = [g for g in answers if g["label"] in TEMPLATES]
            unasked = sum(len(g["unqueried"]) for g in made)
            calls = sum(len(g["cells"]) for g in answers)
            n = len(rows)
            require(
                val["cell_queries"] == calls and val["mean_queries"] == calls / n,
                "queries",
            )
            for metric, (num, den) in {
                "accuracy": (n - singles - fp + hits, n),
                "single_recall": (hits, singles),
                "false_single": (fp, n - singles),
                "wrong_side": (wrong, singles),
                "claim_precision": (hits, claims),
                "complete_evidence": (complete, claims),
                "template_coverage": (len(made), n),
                "forecast_errors": (
                    sum(len(g["missed_cells"]) for g in made),
                    8 * len(made),
                ),
                "unqueried_coverage": (unasked, 8 * n - calls),
                "unqueried_errors": (
                    sum(len(g["missed_unqueried"]) for g in made),
                    unasked,
                ),
            }.items():
                require(
                    val[metric]
                    == {"n": num, "d": den, "value": num / den if den else None},
                    "bad " + metric,
                )
                count += 1
    return count


def python_pairs(folder):
    doc = read(folder / "transfer.json")
    if doc["status"] == "BLOCKED_INTERPRETATION":
        return {"status": doc["status"]}
    trials = defaultdict(list)
    for seed, package in product(SEEDS, ("T1", "T2", "T3", "T4")):
        for i, j, e, w, trial, code, reason, *other in read(
            folder / f"run-{seed}" / (package + ".json")
        )["rows"]:
            require((code == 0) == (reason == "ok"), "inconsistent diagnostic")
            trials[package, i, j, e, w].append(int(code != 0))
    require(len(trials) == 128, "Python configurations")
    for row in doc["cases"]:
        signature = ""
        for xyz in AXES:
            c, d, e = map(int, xyz)
            group = trials[row["family"], row["pair"] + c, d, e, row["operation"]]
            require(
                len(group) == 10 and len(set(group)) == 1, "Python trial consistency"
            )
            signature += str(group[0])
        check_case(row, signature)
    return dict(
        configurations=len(trials),
        cases=len(doc["cases"]),
        aggregate_rates=check_metrics(doc["cases"], doc["methods"], False),
    )


def typechecks(folder):
    doc = read(folder / "calendar.json")
    if doc["status"] == "BLOCKED_INTERPRETATION":
        return {"status": doc["status"]}
    data = read(Path(__file__).resolve().parents[2] / "radar_calendar" / "inputs.json")
    trials = defaultdict(list)
    n = 0
    for seed in SEEDS:
        for path in (folder / str(seed)).glob("*.json"):
            item = read(path)
            name = item["name"]
            v = item["compiler"].removeprefix("typescript-").removesuffix(".tgz")
            libraries = list(dict.fromkeys(data["selected"][name]))
            for i, e, trial, value, _ in item["rows"]:
                n += 1
                require(
                    value["sentinel"] == 2322
                    and value["errors"] == sum(value["counts"].values()),
                    "type diagnostics",
                )
                trials[name, v, libraries[i], e].append(int(bool(value["counts"])))
    require(
        n == 1120
        and len(trials) == 112
        and all(len(g) == 10 and len(set(g)) == 1 for g in trials.values()),
        "calendar configurations",
    )
    checked = 0
    summaries = {}
    for part in ("adjacent", "longer"):
        seen = set()
        targets = Counter()
        for row in doc[part]["cases"]:
            key = row["package"]
            start, end = row["years"]
            require(
                (end - start == 1) == (part == "adjacent")
                and 2022 <= start < end <= 2025,
                "annual dates",
            )
            seen.add((key, start, end))

            def pair(name):
                return [data["selected"][name][y - 2022] for y in (start, end)]

            c, d = pair("typescript"), pair(key)
            require(
                row["compilers"] == c and row["libraries"] == d, "annual calendar pair"
            )
            signature = "".join(
                str(trials[key, cc, dd, e][0]) for cc, dd, e in product(c, d, (0, 1))
            )
            targets[check_case(row, signature)] += 1
            r = row["reversions"]
            expected = [
                label
                for i, label in zip(
                    (3, 5, 6), ("client", "dependency", "context"), strict=True
                )
                if signature[7] == "1" and signature[i] == "0"
            ]
            require(
                r["confirmed"] == expected == r["first_reversions"],
                "one-step calendar recovery",
            )
        require(
            len(seen) == 12 and dict(targets) == doc[part]["targets"],
            "calendar case list",
        )
        summaries[part] = dict(targets)
        checked += check_metrics(doc[part]["cases"], doc[part]["methods"], True)
    return dict(
        configurations=len(trials), cases=24, aggregate_rates=checked, targets=summaries
    )


def historical(folder, extended=False):
    report = read(folder / "summary.json")
    n = 0
    for key, versions in report.items():
        if extended:
            versions = [versions["reference"], *versions["versions"][2:]]
        for seed in SEEDS:
            rows = read(folder / f"{key}-{seed}.json")["rows"]
            n += len(rows)
            for i, row in enumerate(versions):
                subset = [r for r in rows if r[0] == i]
                count = sum(r[2] != 0 for r in subset)
                require(
                    len(subset) == 5
                    and count == row["failures_out_of_five"][SEEDS.index(seed)],
                    "neighboring-release count",
                )
    require(n == (80 if extended else 160), "historical trials")
    return n
