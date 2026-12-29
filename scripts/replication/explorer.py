"""Generate a single-file, offline evidence viewer from checked records."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import tempfile

from radar_v2 import design, policy, replay
from radar_v2.acquire import SEEDS
from radar_v2.files import read, require, sha
from scripts.replication import alternatives, previous, records, tables

ASSETS = Path(__file__).resolve().parents[1] / "explorer"
METHODS = (*policy.POLICIES, *alternatives.PANELS, "certificate")
FAMILIES = tuple(
    f"{prefix}{i:02}"
    for prefix, n in (("P", 4), ("J", 4), ("A", 5))
    for i in range(1, n + 1)
)
METRICS = (
    "exact",
    "unique_recall",
    "false_unique",
    "claim_precision",
    "matrix_supported_claims",
    "eligible_routing",
    "unsupported_routing",
    "challenge_safety",
    "challenge_exact",
    "wrong_slot",
)
EXITS = {0: ".", 42: "L", 43: "C", 44: "E", 45: "I", -11: "S"}


def summary(value):
    m = value["metrics"]
    return {
        **{k: [m[k]["n"], m[k]["d"]] for k in METRICS},
        "cells": m["cells_per_core"]["n"] / m["exact"]["d"],
        "actions": value["cost"]["mean"],
    }


def observed(main, seed, key):
    trials = read(main / f"run-{seed}" / (key + ".json"))["rows"]
    table = {(w, c, i): EXITS[code] for w, c, i, code, *_ in trials}
    require(len(table) == 480, "incomplete trial display")
    return {
        w: "".join(table[w, c, i] for c in design.CELLS for i in range(5))
        for w in design.WORKLOADS
    }


def blocked():
    with tempfile.TemporaryDirectory() as work:
        source = Path(work) / "old"
        records.restore(previous.PUBLIC, source)
        main = source / "main"
        report = read(main / "report.json")
        require(report["status"] == previous.STATUS, "original integrity check")
        return {
            seed: dict(
                observations=observed(main, seed, "J03"),
                accuracy=report["acquisitions"][str(seed)]["compatibility"]["policies"][
                    "full"
                ]["metrics"]["exact"],
            )
            for seed in SEEDS
        }


def package(main, extra, review, seed, lookup, shared):
    part = str(seed)
    folder = main / f"replay-{seed}"
    rows = read(folder / "deck.json")
    design.validate_deck(rows, FAMILIES)
    indices = {tuple(r[1:]): i for i, r in enumerate(rows)}
    order = [
        indices[(k, w, flip, n)]
        for k in FAMILIES
        for w in design.WORKLOADS
        for flip in (False, True)
        for n in design.NOTES
    ]
    signals = {k: observed(main, seed, k) for k in FAMILIES}
    histories = {}
    for key in METHODS:
        path = (
            folder / (key + ".json.gz")
            if key in policy.POLICIES
            else extra / f"{key}-{seed}.json.gz"
        )
        history = replay.unpack(path)["histories"]
        entries = []
        for i in order:
            messages = history[i][0]
            key_id = tuple(map(tuple, messages))
            if key_id not in lookup:
                lookup[key_id] = len(shared)
                shared.append(messages)
            entries.append(lookup[key_id])
        histories[key] = entries
    run = read(main / "report.json")["acquisitions"][part]
    additions = read(extra / "extras.json")[part]
    cert = read(extra / "certificate.json")[part]
    scores = {}
    for group in ("compatibility", "historical"):
        standard = {k: summary(v) for k, v in run[group]["policies"].items()}
        standard.update({k: summary(v[group]) for k, v in additions.items()})
        scores[group] = standard
    return dict(
        observed=signals,
        shuffle=design.shuffle_control(FAMILIES, seed),
        traces=histories,
        scores=scores,
        certificate=cert,
        routing=review[part]["routes"],
        checks=run["checks"],
        metadata={k: v for k, v in run["metadata"].items() if k != "null_hit_counts"},
    )


def presentation(case):
    return dict(
        truth=case["truth"],
        signature=case["signature"],
        predictions={
            k: [
                [v["label"], v["cells"], v["missed_unqueried"], v["prediction"]]
                for v in rows
            ]
            for k, rows in case["predictions"].items()
        },
    )


def paired(root):
    report = read(root / "transfer.json")
    if report["status"] != "FINITE_TRANSFER_ONLY":
        return {"status": report["status"]}
    rows = {
        key: read(root / "run-314159" / (key + ".json"))["rows"]
        for key in ("T1", "T2", "T3", "T4")
    }
    cases = []
    for case in report["cases"]:
        key, idx, w = case["family"], case["pair"], case["operation"]
        reasons = []
        for coords in design.CELLS:
            c, d, e = map(int, coords)
            values = {r[6] for r in rows[key] if r[0:4] == [idx + c, d, e, w]}
            reasons.append(sorted(values))
        cases.append(
            dict(
                **presentation(case),
                family=key,
                operation=w,
                clients=case["clients"],
                dependencies=case["dependencies"],
                reasons=reasons,
            )
        )
    return dict(
        status=report["status"],
        cases=cases,
        targets=report["targets"],
        methods={
            method: [row["canonical"]["total"], row["swapped"]["total"]]
            for method, row in report["methods"].items()
        },
    )


def calendar(root):
    doc = read(root / "calendar.json")
    if doc["status"] != "FINITE_CALENDAR_ONLY":
        return {key: {"status": doc["status"]} for key in ("adjacent", "longer")}
    cells = {
        (v["package"], v["compiler"], v["library"], v["context"]): v
        for v in doc["cells"]
    }
    panels = {}
    for group in ("adjacent", "longer"):
        cases = []
        for case in doc[group]["cases"]:
            package = case["package"]
            reasons = []
            for coords in design.CELLS:
                c, d, e = map(int, coords)
                cell = cells[
                    package,
                    "typescript-" + case["compilers"][c] + ".tgz",
                    package + "-" + case["libraries"][d] + ".tgz",
                    e,
                ]
                n = cell["errors"]
                reasons.append(
                    ["ok"]
                    if n == [0]
                    else ["–".join(map(str, n)) + (" error" if n == [1] else " errors")]
                )
            cases.append(
                dict(
                    **presentation(case),
                    family=package,
                    operation=" → ".join(map(str, case["years"])),
                    clients=case["compilers"],
                    dependencies=case["libraries"],
                    reasons=reasons,
                )
            )
        panels[group] = dict(
            cases=cases,
            targets=doc[group]["targets"],
            status=doc["status"],
            methods={
                k: [v["canonical"], v["swapped"]]
                for k, v in doc[group]["methods"].items()
            },
        )
    return panels


def classifiers(root):
    result = {}
    for variant in ("pretrained", "reinitialized"):
        predictions = {}
        doc = read(root / (variant + ".json"))
        for run in doc["results"]["seeds"]:
            predictions[run["seed"]] = {
                method: "".join(
                    k if k in ("x", "y") else "-" for k in run[method][:256]
                )
                for method in ("trained", "untrained", "nearest")
            }
        result[variant] = predictions
    return result


def data(root):
    main = root / "main"
    report = read(main / "report.json")
    require(report["suite"] == "interventions-v2.1", "wrong source")
    lookup = {}
    history = []
    review = read(root / "review.json")
    panels = {
        seed: package(main, root / "extra", review, seed, lookup, history)
        for seed in SEEDS
    }
    return dict(
        status=report["status"],
        report=sha(main / "report.json"),
        panels=panels,
        history=history,
        blocked=blocked(),
        interop=read(root / "interop" / "report.json"),
        families=FAMILIES,
        info=design.public_manifests(),
        gold=[v[0] for v in design.GOLD.values()],
        methods=METHODS,
        transfer=paired(root / "paired"),
        calendar=calendar(root / "calendar"),
        earlier=read(root / "follow-up" / "summary.json"),
        maintenance=read(root / "patches" / "summary.json"),
        grid=classifiers(root / "grid"),
    )


def render(view, destination):
    template = (ASSETS / "template.html").read_text()
    content = json.dumps(
        view, sort_keys=True, ensure_ascii=True, allow_nan=False, separators=(",", ":")
    ).replace("<", "\\u003c")
    html = (
        template.replace("/*STYLE*/", (ASSETS / "style.css").read_text())
        .replace("/*SCRIPT*/", (ASSETS / "app.js").read_text())
        .replace("/*RECORDS*/", content)
    )
    require(
        all(token not in html for token in ("/*RECORDS*/", "/*STYLE*/", "/*SCRIPT*/")),
        "incomplete viewer",
    )
    destination.write_text(html, encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path)
    parser.add_argument("--public", type=Path, default=records.PUBLIC)
    args = parser.parse_args()
    require(not args.out.exists(), "use a new destination")
    with tempfile.TemporaryDirectory() as work:
        extracted = Path(work) / "data"
        index = records.restore(args.public, extracted)
        require(
            records.audit_files(extracted) == index["audit"], "archive rescore differs"
        )
        require(
            index["summaries"] == tables.compare(extracted, args.public),
            "tables differ",
        )
        render(data(extracted), args.out)
    print("Viewer created", args.out.name)
