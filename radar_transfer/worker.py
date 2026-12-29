"""Run a complete paired-release grid in a disposable, offline Python environment."""

from __future__ import annotations

import hashlib
import itertools
import json
import os
from pathlib import Path
import random
import resource
import subprocess
import sys
import time


def check(ok, reason):
    if not ok:
        raise RuntimeError(reason)


def schedule(key, seed):
    trials = list(itertools.product(range(4), range(2), range(2), range(2), range(5)))
    random.Random(f"paired/{seed}/{key}").shuffle(trials)
    return trials


def execute(command, timeout):
    return subprocess.run(
        command,
        cwd="/work",
        stdin=subprocess.DEVNULL,
        capture_output=True,
        timeout=timeout,
        check=False,
    )


def install(names, where, artifacts):
    cmd = [
        sys.executable,
        "-Im",
        "pip",
        "install",
        "--no-index",
        "--no-deps",
        "--disable-pip-version-check",
        "--no-cache-dir",
        "--compile",
        "--target",
        where,
    ]
    installed = {}
    for name in names:
        source = Path("/inputs") / name
        expected = artifacts[name]
        check(
            source.stat().st_size == expected["size"]
            and hashlib.sha256(source.read_bytes()).hexdigest() == expected["sha256"],
            "incorrect wheel",
        )
        cmd.append(str(source))
        installed[expected["project"]] = expected["version"]
    if names:
        result = execute(cmd, 240)
        check(
            result.returncode == 0,
            "offline installation: " + result.stderr.decode("utf8", "replace")[-600:],
        )
    return installed


def acquire(spec):
    key, seed = spec["family"], spec["seed"]
    files = spec["artifacts"]
    common = install(spec["support"], "/work/support", files)
    directories = {}
    for prefix, kind in [("c", "clients"), ("d", "dependencies")]:
        for i, name in enumerate(spec[kind]):
            slot = f"/work/{prefix}{i}"
            directories[slot] = install([name], slot, files)
    rows = []
    for c, d, e, w, i in schedule(key, seed):
        paths = [f"/work/c{c}", f"/work/d{d}"]
        installed = {path: directories[path] for path in paths}
        if common:
            installed["/work/support"] = common
        job = dict(family=key, installed=installed, old_call=bool(w), strict=bool(e))
        result = execute(
            [sys.executable, "-I", "-B", "/runtime/probe.py", json.dumps(job)], 45
        )
        check(
            result.returncode in (0, 42)
            and len(result.stdout) < 1200
            and len(result.stderr) < 100_000,
            f"{key} {(c, d, e, w, i)} exit {result.returncode} "
            + result.stderr.decode("utf8", "replace")[-670:],
        )
        details = json.loads(result.stdout)
        check((details[0] == "ok") == (result.returncode == 0), "ambiguous result")
        rows.append(
            [
                c,
                d,
                e,
                w,
                i,
                result.returncode,
                *details,
                hashlib.sha256(result.stderr).hexdigest(),
            ]
        )
    return rows


if __name__ == "__main__":
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    os.environ["TMPDIR"] = "/work"
    started = time.monotonic()
    acquired = acquire(json.load(sys.stdin))
    print(
        json.dumps(dict(rows=acquired, duration_s=round(time.monotonic() - started, 3)))
    )
