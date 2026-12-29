"""Measure persistence of the five historical predicates on neighboring releases."""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
import os
from pathlib import Path
import shutil
import tempfile
from urllib.parse import urlparse
from urllib.request import urlopen

from radar_v2 import engine
from radar_v2.acquire import SEEDS, HEX
from radar_v2.files import (
    HERE,
    canonical,
    decode,
    digest,
    lock,
    read,
    require,
    sha,
    verify_file,
    write,
)
from .release_worker import schedule

HOME = Path(__file__).resolve().parent
PINS = HOME / "follow_up.json"
CASES = ("A01", "A02", "A03", "A04", "A05")
RUNTIME = [HERE / "worker.py", HERE / "probe.py", HOME / "release_worker.py"]
OUTCOMES = {key: (-11 if key == "A05" else 42) for key in CASES}


def plan(key, seed):
    data = lock()
    manifest = read(PINS)
    group = data["families"][key]
    wheels = manifest["families"][key]
    original, reported = group["versions"]
    require(
        seed in SEEDS
        and key in CASES
        and wheels[0] == original
        and wheels[-2] == reported
        and len(set(wheels)) == len(wheels)
        and len(wheels) == (4 if key == "A01" else 3),
        "unexpected historical design",
    )
    pins = {**data["artifacts"], **manifest["additional_files"]}
    require(
        all(pins[w]["project"] == group["component"] for w in wheels),
        "package selection",
    )
    return dict(
        key=key,
        seed=seed,
        wheels=wheels,
        support=group["support"],
        image=group["image"],
        files={w: pins[w] for w in [*wheels, *group["support"]]},
    )


def inputs(folder, download=False):
    selected = {}
    for key in CASES:
        selected.update(plan(key, SEEDS[0])["files"])
    if download:
        folder.mkdir(parents=True, exist_ok=True)
    for name, pin in selected.items():
        url = urlparse(pin["url"])
        require(
            Path(name).name == name
            and name.endswith(".whl")
            and url.scheme == "https"
            and url.netloc == "files.pythonhosted.org"
            and Path(url.path).name == name
            and 0 < pin["size"] < 100_000_000,
            "unexpected wheel source",
        )
        file = folder / name
        if not file.exists() and download:
            with tempfile.TemporaryDirectory(dir=folder) as temp:
                staged = Path(temp) / name
                # Only a pinned HTTPS PyPI file is accepted. Verify before installation.
                with urlopen(pin["url"], timeout=120) as conn:  # nosec B310
                    require(conn.geturl() == pin["url"], "wheel redirect")
                    staged.write_bytes(conn.read(pin["size"] + 1))
                verify_file(staged, pin)
                os.link(staged, file)
        verify_file(file, pin)
    return len(selected)


def provenance(spec):
    return dict(
        family=spec["key"],
        seed=spec["seed"],
        plan=digest(spec),
        image=spec["image"],
        image_id=engine.IMAGE_IDS[spec["image"]],
        source={
            f.name: sha(f) for f in [*RUNTIME, Path(__file__), PINS, HERE / "engine.py"]
        },
        status="COMPLETED",
        network="none",
        cleanup="verified",
        limits=engine.limits(3072, 1, 3600),
    )


def validate(spec, doc):
    key = spec["key"]
    expected = provenance(spec)
    require(
        set(doc) == set(expected) | {"rows", "seconds", "fixture_sha256", "created_utc"}
        and all(canonical(doc[k]) == canonical(v) for k, v in expected.items())
        and datetime.fromisoformat(doc["created_utc"]).utcoffset()
        == timezone.utc.utcoffset(None)
        and type(doc["seconds"]) in (int, float)
        and 0 < doc["seconds"] <= 3600,
        "source or runtime record",
    )
    fixture = doc["fixture_sha256"]
    require(
        (isinstance(fixture, str) and HEX.fullmatch(fixture))
        if key == "A01"
        else fixture is None,
        "pickle fixture digest",
    )
    order = schedule(spec["seed"], key, len(spec["wheels"]))
    require(len(order) == len(doc["rows"]), "incomplete trial records")
    for pair, row in zip(order, doc["rows"], strict=True):
        require(isinstance(row, list) and len(row) == 5, "invalid trial fields")
        i, j, code, details, stderr = row
        require(
            canonical([i, j]) == canonical(pair)
            and type(code) is int
            and code in (0, OUTCOMES[key])
            and isinstance(details, dict)
            and isinstance(stderr, str)
            and HEX.fullmatch(stderr),
            "release trial order or outcome",
        )
        if key == "A03":
            require(
                set(details)
                == {
                    "dtype",
                    "second_type",
                    "first_preserved",
                    "missing",
                    "literal_none",
                }
                and all(
                    type(details[k]) is bool
                    for k in ("first_preserved", "missing", "literal_none")
                )
                and all(
                    isinstance(details[k], str) and details[k]
                    for k in ("second_type", "dtype")
                )
                and (code == 0)
                == (details["first_preserved"] and details["literal_none"])
                and details["literal_none"] == (details["second_type"] == "NoneType")
                and (not details["literal_none"] or details["missing"]),
                "A03 predicates disagree",
            )
        else:
            require(details == {}, "unrecognized trial detail")
    return doc


def acquire(folder, spec):
    with tempfile.TemporaryDirectory() as temp:
        stage = Path(temp)
        for group, paths in [
            ("runtime", RUNTIME),
            ("inputs", [folder / f for f in spec["files"]]),
        ]:
            target = stage / group
            target.mkdir()
            target.chmod(0o755)
            for path in paths:
                shutil.copyfile(path, target / path.name)
                (target / path.name).chmod(0o444)
        with engine.isolated(
            spec["image"],
            ["python", "-I", "-B", "/runtime/release_worker.py"],
            {"/runtime": stage / "runtime", "/inputs": stage / "inputs"},
            slot=3,
        ) as (container, image_id):
            engine.check_identity(spec["image"], image_id)
            measured = decode(engine.execute(container, canonical(spec), timeout=3600))
    doc = dict(
        **provenance(spec),
        **measured,
        created_utc=datetime.now(timezone.utc).isoformat(),
    )
    return validate(spec, doc)


def summarize(key, measurements):
    rows = []
    for i, wheel in enumerate(plan(key, SEEDS[0])["wheels"]):
        readings = [[r for r in doc["rows"] if r[0] == i] for doc in measurements]
        counts = [sum(row[2] != 0 for row in group) for group in readings]
        details = {canonical(r[3]) for group in readings for r in group}
        rows.append(
            dict(
                version=wheel.split("-")[1],
                failures_out_of_five=counts,
                details=[decode(d) for d in sorted(details)],
                stable=counts in ([0, 0], [5, 5]) and len(details) == 1,
            )
        )
    return rows


def recount(folder):
    result = {}
    for key in CASES:
        records = [
            validate(plan(key, s), read(folder / f"{key}-{s}.json")) for s in SEEDS
        ]
        require(
            records[0]["fixture_sha256"] == records[1]["fixture_sha256"],
            "different inputs",
        )
        result[key] = summarize(key, records)
    return result


def verify(folder):
    require(
        set(p.name for p in folder.iterdir())
        == {"summary.json"} | {f"{k}-{s}.json" for k in CASES for s in SEEDS},
        "incomplete release directory",
    )
    result = recount(folder)
    require(
        canonical(result) == canonical(read(folder / "summary.json")),
        "historical recount differs",
    )
    return result


def run(folder, output):
    inputs(folder)
    output.mkdir(parents=True, exist_ok=False)
    for seed in SEEDS:
        for key in CASES:
            try:
                doc = acquire(folder, plan(key, seed))
            except Exception as exc:
                write(
                    output / f"{key}-{seed}.blocked.json",
                    dict(status="BLOCKED", family=key, seed=seed, error=str(exc)),
                )
                raise
            write(output / f"{key}-{seed}.json", doc)
            print(seed, key, len(doc["rows"]), flush=True)
    write(output / "summary.json", recount(output))
    verify(output)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    sub = cli.add_subparsers(dest="action", required=True)
    for mode in ("fetch", "verify", "run"):
        cmd = sub.add_parser(mode)
        if mode != "verify":
            cmd.add_argument("inputs", type=Path)
        if mode != "fetch":
            cmd.add_argument("output", type=Path)
    opts = cli.parse_args()
    if opts.action == "fetch":
        print(inputs(opts.inputs, download=True), "verified wheels")
    elif opts.action == "run":
        run(opts.inputs, opts.output)
    else:
        verify(opts.output)
        print("Verified both neighboring-release acquisitions")
