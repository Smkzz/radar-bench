"""Evaluator-side acquisition worker. No labels, predictions or scorers are present."""

from __future__ import annotations

import hashlib
import itertools
import json
import os
from pathlib import Path, PurePosixPath
import random
import resource
import shutil
import subprocess
import sys
import tarfile
import time

WORK = Path("/work")
CACHE = Path("/inputs")
CELLS = tuple("".join(c) for c in itertools.product("01", repeat=3))
WORKLOADS = tuple(f"w{i:02}" for i in range(12))
TRIALS = 5


def check(ok, why):
    if not ok:
        raise RuntimeError(why)


def command(args, timeout):
    return subprocess.run(
        args,
        cwd=WORK,
        stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        timeout=timeout,
        check=False,
    )


def install(files, destination):
    p = command(
        [
            sys.executable,
            "-Im",
            "pip",
            "install",
            "--no-index",
            "--disable-pip-version-check",
            "--no-cache-dir",
            # Compile standard Python bytecode once. Each probe still uses -B
            # and a fresh process. Installation caches no trial results.
            "--compile",
            "--no-deps",
            "--target",
            str(destination),
            *[str(CACHE / name) for name in files],
        ],
        180,
    )
    check(
        p.returncode == 0,
        "wheel installation: " + p.stderr.decode("utf8", "replace")[-600:],
    )


def unpack(file, slot, *, node=False):
    """Only copy regular distribution files in the selected subdirectory."""
    total = 0
    with tarfile.open(CACHE / file) as archive:
        for entry in archive:
            parts = PurePosixPath(entry.name).parts
            if not entry.isfile() or len(parts) < 2:
                continue
            check(
                not PurePosixPath(entry.name).is_absolute() and ".." not in parts,
                "archive path",
            )
            if node and parts[1:] != ("bin", "node"):
                continue
            if not node:
                check(parts[0] == "package", "npm package prefix")
            dst = slot.joinpath(*parts[1:])
            dst.parent.mkdir(parents=True, exist_ok=True)
            total += entry.size
            check(total < 170_000_000, "distribution size")
            with archive.extractfile(entry) as src, dst.open("xb") as out:
                shutil.copyfileobj(src, out)
            if node:
                dst.chmod(0o555)
    check(total > 0, "empty archive")


def deployment(workload, c, e):
    """Select a client implementation, operating inputs and local resource.

    The dependency switch is handled independently by the interpreter's site
    directory. No outcome is assigned by this manifest.
    """
    base = "portable"
    edge = "legacy"
    exact = "cents"
    truncate = "truncate"
    current = bool(c)
    incident = bool(e)
    price = "1.15"
    # Compatibility callers, payment implementations and configuration profiles
    # are crossed independently of package installation.
    rows = {
        "w00": (base, truncate if current else exact, price, False, False),
        "w01": (edge, exact, price, False, False),
        "w02": (edge if current else base, exact, price, False, False),
        "w03": (edge, truncate if current else exact, price, False, False),
        "w04": (base, exact, price, True, False),
        "w05": (
            base,
            truncate if current else exact,
            price if incident else "1.00",
            False,
            False,
        ),
        "w06": (edge if incident else base, exact, price, False, False),
        "w07": (base, truncate, price, False, False),
        "w08": (base, exact, price, False, True),
        "w09": (base, exact, price, False, False),
        "w10": (base if current else edge, exact, price, False, False),
        "w11": (edge, exact, price, True, False),
    }
    call, calc, amount, needs_resource, intermittent = rows[workload]
    # The new client serializes a padded monetary field even where the
    # patch is behavior preserving. The incident configuration has a
    # different local snapshot for every workload.
    if current:
        amount = amount.zfill(5)
    return dict(
        call=call,
        calculation=calc,
        amount=amount,
        configuration="incident" if incident else "reference",
        needs_resource=needs_resource,
        intermittent=intermittent,
    )


def draw(seed, key, workload, cell, trial):
    return hashlib.sha256(
        f"{seed}/{key}/{workload}/{cell}/{trial}".encode()
    ).hexdigest()


def schedule(seed, key):
    rows = list(itertools.product(WORKLOADS, CELLS, range(TRIALS)))
    random.Random(f"execution/{seed}/{key}").shuffle(rows)
    return rows


def acquire(spec):
    key, seed = spec["family"], spec["seed"]
    sites = [WORK / "old", WORK / "new"]
    javascript = spec["ecosystem"] == "javascript"
    files = spec["files"]
    for name, pin in files.items():
        path = CACHE / name
        check(
            path.stat().st_size == pin["size"]
            and hashlib.sha256(path.read_bytes()).hexdigest() == pin["sha256"],
            "bad input " + name,
        )
    if javascript:
        unpack(spec["node"], WORK, node=True)
        version = command([str(WORK / "bin/node"), "--version"], 10)
        check(
            version.returncode == 0 and version.stdout.strip() == b"v20.18.1",
            "node runtime",
        )
    for slot, artifact in zip(sites, spec["versions"]):
        if javascript:
            unpack(artifact, slot)
        else:
            install([artifact, *spec["support"]], slot)
    command_prefix = (
        [str(WORK / "bin/node"), "/runtime/probe.js"]
        if javascript
        else [sys.executable, "-I", "-B", "-X", "faulthandler", "/runtime/probe.py"]
    )
    for profile in ("reference", "incident"):
        config = WORK / profile
        config.mkdir()
        original = profile == "reference"
        if original:
            (config / "inventory.csv").write_text("sku,stock\n1,7\n")
        (config / "profile.json").write_text(
            json.dumps(
                {
                    "schema": 1 if original else 2,
                    "resolved_major": 2 if original else 3,
                    "locale": "en_US" if original else "de_DE",
                    "price": "1.15" if original else "1,15",
                }
            )
        )
    resource_type = ["inventory", "schema", "resolver", "locale"][
        (int(key[-2:]) - 1) % 4
    ]

    def launch(index, parameters):
        job = dict(
            parameters,
            channel=resource_type,
            family=key,
            package=spec["component"],
            version=files[spec["versions"][index]]["version"],
        )
        return command(
            [*command_prefix, str(sites[index]), json.dumps(job, sort_keys=True)], 45
        )

    if key == "A01":
        prepared = launch(0, {"prepare": True})
        check(prepared.returncode == 0, "unable to write A01 fixture")
    rows = []
    for w, cell, i in schedule(seed, key):
        c, d, e = map(int, cell)
        token = draw(seed, key, w, cell, i)
        params = deployment(w, c, e)
        p = launch(d, dict(params, draw=token))
        code = p.returncode
        if key == "A05" and params["call"] == "legacy" and code == -11:
            check(
                b"enter-iso8601" in p.stderr and b"Segmentation fault" in p.stderr,
                "unrelated process termination",
            )
        else:
            check(
                code in (0, 42, 43, 44, 45),
                f"{key} {w} {cell} trial {i}, unexpected exit {code} "
                + p.stderr.decode("utf-8", "replace")[-550:],
            )
        check(p.stdout == b"" and len(p.stderr) < 100_000, "unexpected process output")
        rows.append([w, cell, i, code, token, hashlib.sha256(p.stderr).hexdigest()])
    return rows


if __name__ == "__main__":
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    os.umask(0o022)
    os.environ["TMPDIR"] = str(WORK)
    started = time.monotonic()
    acquisition = acquire(json.load(sys.stdin))
    print(
        json.dumps(
            {"rows": acquisition, "duration_s": round(time.monotonic() - started, 3)},
            separators=(",", ":"),
        )
    )
