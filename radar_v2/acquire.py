"""Acquire full, randomized, crossed observations before candidate replay."""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from pathlib import Path
from queue import SimpleQueue
import re
import shutil
import subprocess
import tempfile

from . import SUITE
from .engine import isolated, execute, limits, check_identity
from .files import (
    HERE,
    canonical,
    decode,
    digest,
    inputs,
    lock,
    read,
    require,
    sha,
    write,
)
from .worker import draw, schedule

SEEDS = (271828, 314159)
RUNTIME = ("worker.py", "probe.py", "probe.js")
HEX = re.compile("[a-f0-9]{64}")


def runtime_digest():
    return digest(
        {
            name: sha(HERE / name)
            for name in (*RUNTIME, "inputs.json", "acquire.py", "engine.py")
        }
    )


def descriptor(data, key, seed):
    record = data["families"][key]
    selected = list(record["versions"]) + list(record["support"])
    if record["ecosystem"] == "javascript":
        selected.append(data["node"])
    return dict(
        family=key,
        seed=seed,
        component=record["component"],
        ecosystem=record["ecosystem"],
        versions=record["versions"],
        support=record["support"],
        node=data["node"],
        files={k: data["artifacts"][k] for k in selected},
    )


def validate(receipt, data, key, seed):
    spec = descriptor(data, key, seed)
    require(
        set(receipt)
        == {
            "suite",
            "status",
            "family",
            "seed",
            "rows",
            "duration_s",
            "image",
            "image_id",
            "runtime",
            "inputs",
            "evidence_digest",
            "created_utc",
            "network",
            "limits",
            "cleanup",
            "isolation_verified",
        },
        "invalid acquisition fields",
    )
    require(
        receipt["suite"] == SUITE
        and receipt["status"] == "COMPLETED"
        and (receipt["family"], receipt["seed"]) == (key, seed),
        "wrong acquisition",
    )
    require(
        receipt["network"] == "none"
        and receipt["isolation_verified"] is True
        and canonical(receipt["limits"]) == canonical(limits(3072, 1, 3600))
        and receipt["cleanup"] == "verified",
        "missing isolation receipt",
    )
    require(
        receipt["image"] == data["families"][key]["image"]
        and re.fullmatch("sha256:[0-9a-f]{64}", receipt["image_id"]),
        "wrong image",
    )
    check_identity(receipt["image"], receipt["image_id"])
    recorded = datetime.fromisoformat(receipt["created_utc"])
    require(recorded.tzinfo == timezone.utc, "missing UTC acquisition time")
    require(
        receipt["inputs"] == digest(spec) and receipt["runtime"] == runtime_digest(),
        "input or runtime drift",
    )
    require(
        type(receipt["duration_s"]) in (int, float)
        and 0 < receipt["duration_s"] <= 3600,
        "timing",
    )
    require(
        receipt["evidence_digest"] == digest(receipt["rows"]), "changed observations"
    )
    plan = schedule(seed, key)
    require(len(receipt["rows"]) == len(plan) == 480, "incomplete acquisition")
    for item, expected in zip(receipt["rows"], plan, strict=True):
        w, cell, i, code, token, err = item
        require(type(i) is int and (w, cell, i) == expected, "wrong trial or order")
        require(
            type(code) is int
            and (code in (0, 42, 43, 44, 45) or (key == "A05" and code == -11)),
            "unknown trial exit",
        )
        require(
            token == draw(seed, key, w, cell, i) and HEX.fullmatch(err),
            "trial evidence",
        )
    return receipt


def run(key, seed, data, cache, slot=0):
    image = data["families"][key]["image"]
    spec = descriptor(data, key, seed)
    with tempfile.TemporaryDirectory(prefix="radar-v2-") as stage:
        runtime = Path(stage) / "runtime"
        copies = Path(stage) / "inputs"
        for directory in (runtime, copies):
            directory.mkdir()
            directory.chmod(0o755)
        for directory, source, files in (
            (runtime, HERE, RUNTIME),
            (copies, cache, spec["files"]),
        ):
            for name in files:
                dest = directory / name
                shutil.copyfile(source / name, dest)
                dest.chmod(0o444)
        with isolated(
            image,
            ["python", "-I", "-B", "/runtime/worker.py"],
            {"/runtime": runtime, "/inputs": copies},
            slot=slot,
        ) as (container, image_id):
            document = decode(execute(container, canonical(spec), timeout=3600))
    receipt = dict(
        suite=SUITE,
        status="COMPLETED",
        family=key,
        seed=seed,
        **document,
        image=image,
        image_id=image_id,
        runtime=runtime_digest(),
        inputs=digest(spec),
        evidence_digest=digest(document["rows"]),
        network="none",
        limits=limits(3072, 1, 3600),
        cleanup="verified",
        isolation_verified=True,
        created_utc=datetime.now(timezone.utc).isoformat(),
    )
    return validate(receipt, data, key, seed)


def acquire(cache: Path, directory: Path, seed: int, workers: int = 2):
    require(
        seed in SEEDS and workers in range(1, 5), "unregistered seed or concurrency"
    )
    data = inputs(cache)
    target = directory / f"run-{seed}"
    target.mkdir(exist_ok=True, parents=True)
    require(
        not list(target.glob("*.blocked.json")),
        "keep blocked records and use a new output directory",
    )
    todo = []
    for key in data["families"]:
        path = target / f"{key}.json"
        if path.exists():
            validate(read(path), data, key, seed)
        else:
            todo.append(key)

    slots = SimpleQueue()
    for i in range(workers):
        slots.put(i + workers * SEEDS.index(seed))

    def task(key):
        slot = slots.get()
        try:
            result = run(key, seed, data, cache, slot)
        except (
            ValueError,
            TypeError,
            KeyError,
            OSError,
            subprocess.SubprocessError,
        ) as exc:
            write(
                target / f"{key}.blocked.json",
                dict(
                    status="BLOCKED",
                    family=key,
                    seed=seed,
                    reason=str(exc)[:1550],
                    runtime=runtime_digest(),
                ),
            )
            print(seed, key, "BLOCKED", flush=True)
            return False
        finally:
            slots.put(slot)
        write(target / f"{key}.json", result)
        print(seed, key, "completed", len(result["rows"]), "process runs", flush=True)
        return True

    with ThreadPoolExecutor(max_workers=workers) as pool:
        jobs = [pool.submit(task, key) for key in todo]
        statuses = [future.result() for future in as_completed(jobs)]
    require(all(statuses), "blocked acquisition, no partial scores")
    panel(directory, seed)


def panel(directory: Path, seed: int):
    data = lock()
    target = directory / f"run-{seed}"
    require(
        seed in SEEDS
        and {p.name for p in target.iterdir()}
        == {k + ".json" for k in data["families"]},
        "incomplete or unexpected panel",
    )
    return {
        key: validate(read(target / (key + ".json")), data, key, seed)
        for key in data["families"]
    }
