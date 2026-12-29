"""Recheck Zod with declaration checks enabled and alternative import options."""

from __future__ import annotations

import argparse
from collections import Counter
import csv
from datetime import datetime, timezone
from io import StringIO
import itertools
from pathlib import Path
import random  # standard deterministic permutation of the three conditions
import shutil
import tempfile

from radar_calendar import acquire as ac
from radar_calendar import analysis, registry
from radar_v2 import engine, files
from radar_v2.acquire import SEEDS, HEX
from radar_v2.files import canonical, read, require, write

MODES = ("reference", "allowSyntheticDefaultImports", "esModuleInterop")
STUDY = "calendar-zod-imports-v1"
SCHEMA = "declarations", "sentinel", "errors", "counts"
PROGRAM = """
import sys, json, os, time
sys.path.insert(0,"/runtime")
import trials
os.umask(0o022)
spec=json.load(sys.stdin)
trials.schedule=lambda s:s['order']
start=time.monotonic()
rows=trials.run(spec)
print(json.dumps(dict(rows=rows,seconds=round(time.monotonic()-start,3))))
"""


def checker():
    """The original checker with declaration checks on and three import settings."""
    source = (ac.HERE / "compile.js").read_text()
    for old, new in [
        ("['0', '1'].includes(context)", "['0', '1', '2'].includes(context)"),
        (
            "skipLibCheck: context === '0',",
            """skipLibCheck: false,
  ...(context === '1' ? {allowSyntheticDefaultImports: true} : {}),
  ...(context === '2' ? {esModuleInterop: true} : {}),""",
        ),
        (
            "declarations, sentinel: 2322,",
            "settings: program.getCompilerOptions(), declarations, sentinel: 2322,",
        ),
    ]:
        require(source.count(old) == 1, "calendar checker changed")
        source = source.replace(old, new)
    return source


def plans(data):
    for seed, compiler in itertools.product(
        SEEDS, ac.ordered_unique(data, "typescript")[-2:]
    ):
        p = ac.plan(data, "zod", compiler, seed)
        p["libraries"] = p["libraries"][-2:]
        p["inputs"] = {
            k: p["inputs"][k] for k in (p["node"], compiler, *p["libraries"])
        }
        order = list(itertools.product(range(2), range(3), range(5)))
        rng = random.Random(f"interop/{compiler}/{seed}")  # nosec B311 - repeatable ordering
        rng.shuffle(order)
        p["order"] = order
        yield p


def name(spec):
    return str(spec["seed"]) + "-" + spec["compiler"].removesuffix(".tgz") + ".json"


def details(spec):
    record = ac.provenance(spec)
    record["suite"] = STUDY
    record["source"]["interop.py"] = files.sha(Path(__file__))
    record["generated_checker"] = files.digest(checker())
    return record


def validate(spec, record):
    pin = details(spec)
    require(
        set(record) == set(pin) | {"rows", "seconds", "created_utc"}
        and all(canonical(record[k]) == canonical(v) for k, v in pin.items()),
        "configuration run identity",
    )
    require(
        len(record["rows"]) == 30
        and 0 < record["seconds"] <= 3600
        and datetime.fromisoformat(record["created_utc"]).tzinfo == timezone.utc,
        "missing configuration trials",
    )
    for row, expected in zip(record["rows"], spec["order"], strict=True):
        require(
            len(row) == 5
            and canonical(row[:3]) == canonical(expected)
            and HEX.fullmatch(row[-1]),
            "configuration order",
        )
        values = row[3].copy()
        options = values.pop("settings")
        # ScriptTarget.ES2020, ModuleKind.CommonJS, NodeJs resolution.
        config = dict(
            target=7,
            module=1,
            moduleResolution=2,
            types=[],
            skipLibCheck=False,
            strict=True,
            noEmit=True,
        )
        if expected[1]:
            config[MODES[expected[1]]] = True
        require(canonical(options) == canonical(config), "unexpected compiler setting")
        ac.validate_outcome(values)
    return record


def execute(spec, cache, archives):
    with tempfile.TemporaryDirectory() as work:
        stage = Path(work)
        for group, paths in [
            ("runtime", ac.PROGRAMS),
            (
                "inputs",
                [
                    (cache if k == spec["node"] else archives) / k
                    for k in spec["inputs"]
                ],
            ),
        ]:
            folder = stage / group
            folder.mkdir()
            folder.chmod(0o755)
            for path in paths:
                target = folder / path.name
                if group == "runtime" and path.name == "compile.js":
                    target.write_text(checker())
                else:
                    shutil.copyfile(path, target)
                target.chmod(0o444)
        with engine.isolated(
            spec["image"],
            ["python", "-I", "-B", "-c", PROGRAM],
            {"/runtime": stage / "runtime", "/inputs": stage / "inputs"},
            slot=4,
        ) as (n, identity):
            engine.check_identity(spec["image"], identity)
            value = files.decode(engine.execute(n, canonical(spec), timeout=3600))
    return dict(
        **value, **details(spec), created_utc=datetime.now(timezone.utc).isoformat()
    )


def summarize(calendar, output):
    require(
        analysis.report(calendar, verify=True) == "FINITE_CALENDAR_ONLY",
        "calendar unavailable",
    )
    data = registry.lock()
    raw = {}
    counts = {}
    baseline = {}
    for spec in plans(data):
        rec = validate(spec, read(output / name(spec)))
        compiler = spec["compiler"]
        seed = spec["seed"]
        prev = read(calendar / (ac.record_name(spec) + ".json"))
        originals = ac.plan(data, "zod", compiler, seed)
        reference = {
            (originals["libraries"][i], j): value
            for i, e, j, value, _ in prev["rows"]
            if e == 1
        }
        for i, k, j, v, _ in rec["rows"]:
            lib = spec["libraries"][i]
            cell = compiler, lib, MODES[k]
            raw.setdefault(cell, []).append({name: v[name] for name in SCHEMA})
            counts.setdefault(cell, Counter())[seed] += int(v["errors"] > 0)
            if k == 0:
                baseline[compiler, lib, seed, j] = all(
                    v[t] == reference[lib, j][t] for t in SCHEMA
                )
    require(len(raw) == 12 and len(baseline) == 40, "missing comparisons")
    rows = []
    for cell, values in sorted(raw.items()):
        require(len(values) == 10, "missing trials")
        rows.append(
            dict(
                compiler=cell[0],
                library=cell[1],
                mode=cell[2],
                failures=[counts[cell][s] for s in SEEDS],
                diagnostic_counts=sorted({v["errors"] for v in values}),
                codes=sorted({k for v in values for k in v["counts"]}),
                stable=len(set(map(files.digest, values))) == 1,
            )
        )
    stable = all(baseline.values()) and all(r["stable"] for r in rows)
    return dict(
        suite=STUDY,
        status="STABLE" if stable else "BLOCKED_INTERPRETATION",
        calendar_matches=sum(baseline.values()),
        checks=120,
        conditions=rows,
    )


def verify(calendar, output):
    required = {name(p) for p in plans(registry.lock())} | {"report.json"}
    require(
        {p.name for p in output.iterdir()} == required, "configuration records missing"
    )
    result = summarize(calendar, output)
    require(
        canonical(result) == canonical(read(output / "report.json")),
        "setting results changed",
    )
    return result


def table(report):
    out = StringIO(newline="")
    writer = csv.writer(out, lineterminator="\n")
    writer.writerow(
        [
            "compiler",
            "library",
            "mode",
            "failures_271828",
            "failures_314159",
            "trials_per_run",
            "error_counts",
            "error_codes",
            "stable",
        ]
    )
    for row in report["conditions"]:
        writer.writerow(
            [
                row["compiler"],
                row["library"],
                row["mode"],
                *row["failures"],
                5,
                "|".join(map(str, row["diagnostic_counts"])),
                "|".join(row["codes"]),
                row["stable"],
            ]
        )
    return out.getvalue().encode()


def collect(cache, archives, calendar, output):
    require(not output.exists(), "preserve previous configuration study")
    data = registry.materialize(registry.lock(), archives)
    pins = files.lock()
    files.verify_file(cache / pins["node"], pins["artifacts"][pins["node"]])
    output.mkdir(parents=True)
    for spec in plans(data):
        try:
            record = execute(spec, cache, archives)
            write(output / name(spec), record)
            validate(spec, record)
        except Exception as exc:
            write(
                output / "blocked.json",
                dict(status="BLOCKED", run=name(spec), reason=str(exc)[:700]),
            )
            raise
        print(name(spec), len(record["rows"]), flush=True)
    write(output / "report.json", summarize(calendar, output))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action", required=True)
    for mode in ("run", "verify"):
        command = sub.add_parser(mode)
        if mode == "run":
            command.add_argument("cache", type=Path)
            command.add_argument("archives", type=Path)
        command.add_argument("calendar", type=Path)
        command.add_argument("output", type=Path)
    opt = parser.parse_args()
    if opt.action == "run":
        collect(opt.cache, opt.archives, opt.calendar, opt.output)
    result = verify(opt.calendar, opt.output)
    print(result["status"])
    raise SystemExit(0 if result["status"] == "STABLE" else 2)
