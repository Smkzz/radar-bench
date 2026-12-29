"""Use the first acquisition for decisions and the second for target contrasts."""

from __future__ import annotations

from collections import Counter, defaultdict
from itertools import combinations
from pathlib import Path

from radar_v2 import files
from radar_v2.acquire import SEEDS
from radar_v2.design import CELLS
from radar_transfer import analysis as paired
from scripts.replication import recovery
from . import ID, PACKAGES, YEARS, COMPILER
from .acquire import read_all, ordered_unique
from .registry import HERE, filename


def collect(data, records):
    tables = {s: defaultdict(dict) for s in SEEDS}
    checks = defaultdict(list)
    for record in records:
        seed, package, compiler = record["seed"], record["name"], record["compiler"]
        library = ordered_unique(data, package)
        for i, e, trial, value, _ in record["rows"]:
            key = package, compiler, library[i], e
            files.require(trial not in tables[seed][key], "duplicate compiler trial")
            tables[seed][key][trial] = int(value["errors"] > 0)
            checks[key].append(value)
    status = []
    issues = []
    variation = []
    for key, results in sorted(checks.items()):
        files.require(
            len(results) == 10
            and all(set(tables[s][key]) == set(range(5)) for s in SEEDS),
            "missing repeated measurement",
        )
        counts = [sum(tables[s][key].values()) for s in SEEDS]
        if counts not in ([0, 0], [5, 5]):
            issues.append(key)
        if len(set(map(files.digest, results))) != 1:
            variation.append(key)
        status.append(
            dict(
                package=key[0],
                compiler=key[1],
                library=key[2],
                context=key[3],
                failures_out_of_five=counts,
                errors=sorted(set(v["errors"] for v in results)),
                diagnostics=sorted({code for v in results for code in v["counts"]}),
            )
        )
    files.require(
        len(status)
        == sum(len(ordered_unique(data, k)) for k in PACKAGES)
        * len(ordered_unique(data, COMPILER))
        * 2,
        "incomplete physical factorial",
    )
    return tables, status, issues, variation


def comparison(data, tables, name, years):
    def releases(pkg):
        return [data["selected"][pkg][YEARS.index(y)] for y in years]

    clients = releases(COMPILER)
    libraries = releases(name)

    def series(seed, cell):
        c, d, e = map(int, cell)
        key = name, filename(COMPILER, clients[c]), filename(name, libraries[d]), e
        return [tables[seed][key][i] for i in range(5)]

    first = {s: series(SEEDS[0], s) for s in CELLS}
    second = {s: series(SEEDS[1], s)[0] for s in CELLS}
    truth = paired.target(second)
    # Independent equivalence check for the signed-difference test.
    signature = "".join(map(str, second.values()))
    files.require(
        truth == {"00001111": "x", "00110011": "y"}.get(signature, "unknown"),
        "type-checking target mismatch",
    )
    predictions = {m: [] for m in paired.METHODS}
    for flipped in (False, True):
        episode = dict(component=name, library_slot="x" if flipped else "y")
        for m in paired.METHODS:
            label, seen = paired.decide(m, episode, first, flipped)
            predictions[m].append(paired.score(label, seen, truth, second))
    return dict(
        package=name,
        years=list(years),
        compilers=clients,
        libraries=libraries,
        unchanged=libraries[0] == libraries[1],
        signature=signature,
        effects=paired.effects(second),
        truth=truth,
        predictions=predictions,
        reversions=recovery.classify({s: v[0] for s, v in first.items()}, second),
    )


def summarize(cases):
    files.require(len(cases) == 12, "incomplete calendar group")
    methods = {}
    for m in paired.METHODS:
        pairs = [c["predictions"][m] for c in cases]
        methods[m] = dict(
            canonical=paired.measures([a for a, _ in pairs]),
            swapped=paired.measures([b for _, b in pairs]),
            inconsistent_relation=sum(a["label"] != b["label"] for a, b in pairs),
            inconsistent_claim=sum(
                (a["label"] if a["claim"] else None)
                != (b["label"] if b["claim"] else None)
                for a, b in pairs
            ),
        )
    return dict(
        cases=cases,
        methods=methods,
        unchanged=sum(v["unchanged"] for v in cases),
        signatures=dict(Counter(v["signature"] for v in cases)),
        targets=dict(Counter(v["truth"] for v in cases)),
        deployed_failures=sum(v["reversions"]["deployed_failure"] for v in cases),
    )


def results(path):
    data, records = read_all(path)
    tables, checks, issues, variation = collect(data, records)
    sources = {
        str(p.relative_to(HERE.parent)): files.sha(p)
        for p in [
            *HERE.glob("*.py"),
            HERE / "PROTOCOL.md",
            HERE / "compile.js",
            HERE / "inputs.json",
            *(
                Path(m.__file__)
                for m in [
                    paired,
                    paired.policy,
                    paired.alternatives,
                    paired.certificate,
                    recovery,
                ]
            ),
        ]
    }
    base = dict(
        suite=ID,
        sources=sources,
        records=files.digest(records),
        cells=checks,
        trials=sum(len(r["rows"]) for r in records),
        instability=issues,
        diagnostic_variation=variation,
    )
    if issues:
        return dict(**base, status="BLOCKED_INTERPRETATION")
    out = {"adjacent": [], "longer": []}
    for name in PACKAGES:
        for i, j in combinations(YEARS, 2):
            out["adjacent" if j == i + 1 else "longer"].append(
                comparison(data, tables, name, (i, j))
            )
    return dict(
        **base,
        status="FINITE_CALENDAR_ONLY",
        **{k: summarize(v) for k, v in out.items()},
    )


def report(path, verify=False):
    target = path / "calendar.json"
    result = results(path)
    if verify:
        files.require(
            files.canonical(result) == files.canonical(files.read(target)),
            "calendar report differs",
        )
    else:
        files.write(target, result)
    return result["status"]
