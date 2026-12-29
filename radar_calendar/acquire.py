"""Calendar measurements are separate from the intervention suite and its gate."""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path
from queue import SimpleQueue
import re
import shutil
import tempfile

from radar_v2 import files, engine
from radar_v2.acquire import SEEDS, HEX
from radar_v2.files import require, canonical
from . import COMPILER, ID, PACKAGES
from .registry import filename, HERE, lock, materialize
from .trials import schedule

PROGRAMS = (HERE / "compile.js", HERE / "trials.py", files.HERE / "worker.py")
CODE = re.compile(r"(consumer|library|standard)/[1-9][0-9]+")
MISSING = {2307, 2688, 2792, 6053, 7016}


def ordered_unique(pins, package):
    return [filename(package, v) for v in dict.fromkeys(pins["selected"][package])]


def plan(data, name, compiler, seed):
    require(
        name in PACKAGES
        and seed in SEEDS
        and compiler in ordered_unique(data, COMPILER),
        "unrecognized calendar cell",
    )
    common = files.lock()
    node = common["node"]
    libraries = ordered_unique(data, name)
    return dict(
        name=name,
        seed=seed,
        node=node,
        compiler=compiler,
        libraries=libraries,
        image=common["families"]["J01"]["image"],
        inputs={
            node: common["artifacts"][node],
            **{k: data["artifacts"][k] for k in [compiler, *libraries]},
        },
    )


def plans(data):
    for seed in SEEDS:
        for name in PACKAGES:
            for compiler in ordered_unique(data, COMPILER):
                yield plan(data, name, compiler, seed)


def record_name(spec):
    return (
        f"{spec['seed']}/{spec['name']}-{spec['inputs'][spec['compiler']]['version']}"
    )


def provenance(spec):
    return dict(
        suite=ID,
        seed=spec["seed"],
        name=spec["name"],
        compiler=spec["compiler"],
        image=spec["image"],
        image_id=engine.IMAGE_IDS[spec["image"]],
        plan=files.digest(spec),
        source={
            p.name: files.sha(p)
            for p in (
                *PROGRAMS,
                HERE / "acquire.py",
                HERE / "inputs.json",
                HERE / "registry.py",
                files.HERE / "engine.py",
            )
        },
        cleanup="verified",
        network="none",
        status="COMPLETED",
        limits=engine.limits(3072, 1, 3600),
    )


def validate_outcome(v):
    require(
        isinstance(v, dict)
        and set(v) == {"errors", "counts", "locations", "sentinel", "declarations"}
        and type(v["declarations"]) is int
        and v["declarations"] > 0
        and type(v["sentinel"]) is int
        and v["sentinel"] == 2322
        and type(v["errors"]) is int
        and v["errors"] >= 0
        and isinstance(v["counts"], dict)
        and isinstance(v["locations"], list),
        "calendar outcome missing a workload or control",
    )
    require(
        all(
            CODE.fullmatch(k)
            and int(k.split("/")[1]) not in MISSING
            and type(n) is int
            and n > 0
            for k, n in v["counts"].items()
        )
        and sum(v["counts"].values()) == v["errors"]
        and len(v["locations"]) == min(v["errors"], 3),
        "incorrect diagnostic counts",
    )
    for code, path, line, column in v["locations"]:
        require(
            code in v["counts"]
            and isinstance(path, str)
            and not path.startswith("/")
            and ".." not in Path(path).parts
            and type(line) is int
            and line >= 1
            and type(column) is int
            and column >= 1,
            "diagnostic location",
        )
    return v


def validate(spec, record):
    expected = provenance(spec)
    require(
        set(record) == set(expected) | {"seconds", "created_utc", "rows"}
        and all(canonical(record[k]) == canonical(v) for k, v in expected.items())
        and type(record["seconds"]) in (int, float)
        and 0 < record["seconds"] <= 3600
        and datetime.fromisoformat(record["created_utc"]).utcoffset()
        == timezone.utc.utcoffset(None),
        "calendar provenance differs",
    )
    expected_rows = schedule(spec)
    require(len(record["rows"]) == len(expected_rows), "incomplete calendar trials")
    for wanted, row in zip(expected_rows, record["rows"], strict=True):
        require(
            isinstance(row, list)
            and len(row) == 5
            and canonical(row[:3]) == canonical(wanted)
            and isinstance(row[4], str)
            and HEX.fullmatch(row[4]),
            "calendar trial or order differs",
        )
        validate_outcome(row[3])
    return record


def execute(spec, node, archives, slot):
    with tempfile.TemporaryDirectory() as work:
        stage = Path(work)
        for label, sources in [
            ("runtime", PROGRAMS),
            (
                "inputs",
                [node, *[archives / f for f in spec["inputs"] if f != spec["node"]]],
            ),
        ]:
            target = stage / label
            target.mkdir()
            target.chmod(0o755)
            for path in sources:
                shutil.copyfile(path, target / path.name)
                (target / path.name).chmod(0o444)
        with engine.isolated(
            spec["image"],
            ["python", "-I", "-B", "/runtime/trials.py"],
            {"/runtime": stage / "runtime", "/inputs": stage / "inputs"},
            slot=slot,
        ) as (n, image_id):
            engine.check_identity(spec["image"], image_id)
            value = files.decode(engine.execute(n, canonical(spec), timeout=3600))
    return validate(
        spec,
        dict(
            **value,
            **provenance(spec),
            created_utc=datetime.now(timezone.utc).isoformat(),
        ),
    )


def acquire(inputs, archives, output, workers=2):
    require(workers in range(1, 5), "invalid calendar concurrency")
    base = files.lock()
    node = inputs / base["node"]
    files.verify_file(node, base["artifacts"][node.name])
    data = materialize(lock(), archives)
    require(
        not list(output.rglob("*.blocked.json")),
        "preserve the failed calendar acquisition",
    )
    slots = SimpleQueue()
    for i in range(workers):
        slots.put(4 - i)

    def acquire_one(spec):
        slot = slots.get()
        try:
            receipt = execute(spec, node, archives, slot)
            files.write(output / (record_name(spec) + ".json"), receipt)
            print(record_name(spec), len(receipt["rows"]), "checks", flush=True)
        except Exception as exc:
            files.write(
                output / (record_name(spec) + ".blocked.json"),
                dict(status="BLOCKED", id=record_name(spec), error=str(exc)),
            )
            raise
        finally:
            slots.put(slot)

    todo = []
    for spec in plans(data):
        path = output / (record_name(spec) + ".json")
        if path.exists():
            validate(spec, files.read(path))
        else:
            todo.append(spec)
    with ThreadPoolExecutor(max_workers=workers) as pool:
        # Keep at most one batch in flight if an unexpected trial blocks the study.
        for i in range(0, len(todo), workers):
            list(pool.map(acquire_one, todo[i : i + workers]))


def read_all(directory):
    data = lock()
    expected = {record_name(spec) + ".json": spec for spec in plans(data)}
    actual = {
        p.relative_to(directory).as_posix() for p in directory.rglob("*") if p.is_file()
    }
    require(
        (actual - {"calendar.json"}) == set(expected),
        "unexpected files or partial calendar run",
    )
    return data, [
        validate(spec, files.read(directory / name)) for name, spec in expected.items()
    ]
