"""Paired-release acquisitions. Require a complete grid and keep all blocked runs."""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
import os
import re
import shutil
import subprocess
import tempfile
from urllib.parse import urlparse
from urllib.request import urlopen

from radar_v2 import engine
from radar_v2.acquire import SEEDS
from radar_v2.files import (
    canonical,
    decode,
    digest,
    read,
    require,
    sha,
    verify_file,
    write,
)
from . import SUITE, worker
from .probe import EXPECTED, wrapped_digest

HERE = Path(__file__).resolve().parent
HEX = re.compile("[0-9a-f]{64}")
RUNTIME = ("worker.py", "probe.py")
FAMILIES = ("T1", "T2", "T3", "T4")


def lock():
    data = read(HERE / "inputs.json")
    require(
        data["suite"] == SUITE
        and tuple(data["families"]) == FAMILIES
        and data["image"] in engine.IMAGE_IDS,
        "transfer identities",
    )
    artifacts = data["artifacts"]
    chosen = set()
    for family in data["families"].values():
        for field, size in [("clients", 4), ("dependencies", 2)]:
            group = family[field]
            require(
                len(set(group)) == len(group) == size
                and len({artifacts[item]["project"] for item in group}) == 1,
                "version group",
            )
            chosen.update(group)
        chosen.update(family["support"])
    require(chosen == set(artifacts) and len(artifacts) == 43, "transfer inventory")
    for name, pin in artifacts.items():
        url = urlparse(pin["url"])
        require(
            name == Path(name).name
            and name.endswith(".whl")
            and url.scheme == "https"
            and url.netloc == "files.pythonhosted.org"
            and 0 < pin["size"] <= 100_000_000
            and HEX.fullmatch(pin["sha256"]),
            "wheel pin",
        )
    return data


def inputs(cache, fetch=False):
    data = lock()
    if fetch:
        cache.mkdir(exist_ok=True, parents=True)
    for name, pin in data["artifacts"].items():
        file = cache / name
        if not file.exists() and fetch:
            with tempfile.TemporaryDirectory(dir=cache) as tmp:
                stage = Path(tmp) / name
                with urlopen(pin["url"], timeout=120) as conn:
                    require(
                        urlparse(conn.geturl()).netloc == "files.pythonhosted.org",
                        "wheel origin",
                    )
                    stage.write_bytes(conn.read(pin["size"] + 1))
                verify_file(stage, pin)
                os.link(stage, file)
        verify_file(file, pin)
    return data


def descriptor(data, key, seed):
    record = data["families"][key]
    files = {f: data["artifacts"][f] for group in record.values() for f in group}
    return dict(family=key, seed=seed, artifacts=files, **record)


def runtime():
    return digest(
        {
            **{p: sha(HERE / p) for p in (*RUNTIME, "acquire.py", "inputs.json")},
            "engine": sha(Path(engine.__file__)),
        }
    )


def validate(doc, data, key, seed):
    require(
        set(doc)
        == {
            "suite",
            "status",
            "seed",
            "family",
            "image",
            "image_id",
            "cleanup",
            "network",
            "limits",
            "runtime",
            "inputs",
            "evidence_digest",
            "created_utc",
            "duration_s",
            "rows",
        },
        "transfer fields",
    )
    require(
        doc["suite"] == SUITE
        and doc["status"] == "COMPLETED"
        and doc["seed"] == seed
        and doc["family"] == key,
        "transfer identity",
    )
    require(
        doc["network"] == "none"
        and doc["cleanup"] == "verified"
        and doc["image"] == data["image"]
        and canonical(doc["limits"]) == canonical(engine.limits(3072, 1, 3600)),
        "transfer execution",
    )
    engine.check_identity(doc["image"], doc["image_id"])
    require(
        datetime.fromisoformat(doc["created_utc"]).tzinfo == timezone.utc
        and type(doc["duration_s"]) in (int, float)
        and 0 < doc["duration_s"] <= 3600,
        "transfer timing",
    )
    require(
        doc["runtime"] == runtime()
        and doc["inputs"] == digest(descriptor(data, key, seed)),
        "transfer provenance",
    )
    require(
        doc["evidence_digest"] == digest(doc["rows"]) and len(doc["rows"]) == 160,
        "transfer trial count or digest",
    )
    expected = {name: typ.__name__ for typ, _, name in EXPECTED[key]}
    for row, trial in zip(doc["rows"], worker.schedule(key, seed), strict=True):
        require(canonical(row[:5]) == canonical(trial), "transfer trial index")
        code, reason, kind, origin, line, detail, err = row[5:]
        require(
            type(code) is int and code in (0, 42) and HEX.fullmatch(err),
            "transfer exit",
        )
        if code == 0:
            require(row[6:-1] == ["ok", None, None, None, None], "invalid pass")
        else:
            require(
                isinstance(kind, str)
                and isinstance(origin, str)
                and origin
                and type(line) is int
                and line > 0
                and HEX.fullmatch(detail),
                "diagnostic fields",
            )
            require(
                (reason == "deprecation" and trial[2] == 1 and kind.endswith("Warning"))
                or (
                    reason == "wrapped_deprecation"
                    and key == "T3"
                    and trial[2] == 1
                    and kind == "SystemError"
                    and detail == wrapped_digest()
                )
                or expected.get(reason) == kind,
                "unexpected exception",
            )
    return doc


def acquire_one(cache, data, key, seed):
    spec = descriptor(data, key, seed)
    with tempfile.TemporaryDirectory(prefix="radar-pairs-") as tmp:
        mounts = {}
        for label, source, names in [
            ("runtime", HERE, RUNTIME),
            ("inputs", cache, spec["artifacts"]),
        ]:
            target = Path(tmp) / label
            target.mkdir()
            target.chmod(0o755)
            for name in names:
                shutil.copyfile(source / name, target / name)
                (target / name).chmod(0o444)
            mounts["/" + label] = target
        with engine.isolated(
            data["image"],
            ["python", "-I", "-B", "/runtime/worker.py"],
            mounts,
            slot=SEEDS.index(seed) + 2,
        ) as (n, identity):
            result = decode(engine.execute(n, canonical(spec), timeout=3600))
    doc = dict(
        suite=SUITE,
        status="COMPLETED",
        seed=seed,
        family=key,
        image=data["image"],
        image_id=identity,
        cleanup="verified",
        network="none",
        limits=engine.limits(3072, 1, 3600),
        runtime=runtime(),
        inputs=digest(spec),
        evidence_digest=digest(result["rows"]),
        created_utc=datetime.now(timezone.utc).isoformat(),
        **result,
    )
    return validate(doc, data, key, seed)


def acquire(cache, directory, seed):
    require(seed in SEEDS, "unknown transfer seed")
    data = inputs(cache)
    target = directory / f"run-{seed}"
    target.mkdir(exist_ok=True, parents=True)
    require(
        not list(target.glob("*.blocked.json")),
        "preserve blocked acquisition and use a new directory",
    )
    for key in FAMILIES:
        file = target / (key + ".json")
        if file.exists():
            validate(read(file), data, key, seed)
            continue
        try:
            doc = acquire_one(cache, data, key, seed)
        except (
            ValueError,
            TypeError,
            KeyError,
            OSError,
            subprocess.SubprocessError,
        ) as exc:
            write(
                target / (key + ".blocked.json"),
                dict(
                    status="BLOCKED",
                    seed=seed,
                    family=key,
                    runtime=runtime(),
                    reason=str(exc)[:1550],
                ),
            )
            print(seed, key, "BLOCKED", flush=True)
            continue
        write(file, doc)
        print(seed, key, "completed", len(doc["rows"]), "process runs", flush=True)
    panel(directory, seed)


def panel(directory, seed):
    data = lock()
    target = directory / f"run-{seed}"
    require(
        seed in SEEDS
        and {p.name for p in target.iterdir()} == {k + ".json" for k in FAMILIES},
        "incomplete paired-release acquisition",
    )
    return {k: validate(read(target / (k + ".json")), data, k, seed) for k in FAMILIES}
