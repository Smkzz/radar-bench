"""Offline check of the historical predicates on neighboring releases."""

from __future__ import annotations

import hashlib
from importlib.metadata import distribution
import itertools
import json
import os
from pathlib import Path
import random
import sys
import time

WORK = Path("/work")


def check(ok, message):
    if not ok:
        raise ValueError(message)


def test(folder, key, dependencies, prepare):
    sys.path.insert(0, folder)
    sys.path.insert(1, "/runtime")
    from probe import historical

    for name, release in dependencies.items():
        package = distribution(name)
        check(
            package.version == release
            and Path(package.locate_file("")).resolve() == Path(folder),
            "an installed version or path disagrees",
        )
    passed = historical(key, "prepare" if prepare else True)
    details = {}
    if key == "A03":
        import pandas as pd

        data = pd.DataFrame({"value": [42, None]}).astype({"value": "Int64"})
        changed = data.replace({pd.NA: None})
        serialized = changed.to_dict()["value"]
        details = dict(
            dtype=str(changed["value"].dtype),
            second_type=type(serialized[1]).__name__,
            first_preserved=bool(serialized[0] == 42),
            missing=bool(pd.isna(serialized[1])),
            literal_none=serialized[1] is None,
        )
        check(
            passed == (details["first_preserved"] and details["literal_none"]),
            "A03 serialization checks disagree",
        )
    print(json.dumps(details))
    return 0 if passed else 42


def schedule(seed, key, n):
    order = list(itertools.product(range(n), range(5)))
    # The acquisition order must be exactly reproducible from the study seed.
    rng = random.Random(f"release/{key}/{seed}")  # nosec B311 - fixed trial order
    rng.shuffle(order)
    return order


def run(plan):
    sys.path.insert(0, "/runtime")
    from worker import command, install

    key = plan["key"]
    files = plan["files"]
    versions = plan["wheels"]
    for filename, pin in files.items():
        raw = (Path("/inputs") / filename).read_bytes()
        check(
            len(raw) == pin["size"]
            and hashlib.sha256(raw).hexdigest() == pin["sha256"],
            "wheel file differs",
        )

    def trial(index, prepare=False):
        pins = [versions[index], *plan["support"]]
        installed = {files[f]["project"]: files[f]["version"] for f in pins}
        process = command(
            [
                sys.executable,
                "-I",
                "-B",
                "-X",
                "faulthandler",
                "/runtime/release_worker.py",
                str(WORK / str(index)),
                key,
                json.dumps(installed),
                "prepare" if prepare else "test",
            ],
            120,
        )
        code = process.returncode
        if key == "A05" and code == -11:
            check(
                b"enter-iso8601" in process.stderr
                and b"Segmentation fault" in process.stderr
                and not process.stdout,
                "unexpected termination",
            )
            fields = {}
        else:
            check(
                code in (0, 42) and (not prepare or code == 0),
                f"{key}/{index} exit {code} "
                + process.stderr.decode("utf8", "replace")[-600:],
            )
            fields = json.loads(process.stdout)
        return code, fields, hashlib.sha256(process.stderr).hexdigest()

    for i, wheel in enumerate(versions):
        install([wheel, *plan["support"]], WORK / str(i))
    fixture = None
    if key == "A01":
        trial(0, prepare=True)
        fixture = hashlib.sha256((WORK / "from-134.pkl").read_bytes()).hexdigest()
    rows = []
    for index, j in schedule(plan["seed"], key, len(versions)):
        rows.append([index, j, *trial(index)])
    return dict(rows=rows, fixture_sha256=fixture)


if __name__ == "__main__":
    import resource

    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    if len(sys.argv) > 1:
        folder, case, raw, mode = sys.argv[1:]
        raise SystemExit(test(folder, case, json.loads(raw), mode == "prepare"))
    os.umask(0o022)
    os.environ["TMPDIR"] = str(WORK)
    start = time.monotonic()
    fields = run(json.load(sys.stdin))
    print(json.dumps(dict(**fields, seconds=round(time.monotonic() - start, 3))))
