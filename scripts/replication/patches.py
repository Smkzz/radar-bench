"""Complete the maintenance series for the two persistent neighboring symptoms."""

from __future__ import annotations

import argparse
import os
from pathlib import Path
import tempfile
from urllib.parse import urlparse
from urllib.request import urlopen

from radar_v2.acquire import SEEDS
from radar_v2.files import read, write, canonical, require, verify_file
from . import follow_up

PINS = Path(__file__).with_suffix(".json")
SERIES = {"A01": "2.1", "A03": "1.4"}


def plan(key, seed):
    spec = follow_up.plan(key, seed)
    data = read(PINS)
    selected = sorted(
        w for w in data if data[w]["version"].startswith(SERIES[key] + ".")
    )
    require(
        [data[w]["version"] for w in selected]
        == [f"{SERIES[key]}.{i}" for i in range(2, 5)],
        "incomplete maintenance series",
    )
    spec["wheels"] = [spec["wheels"][0], *selected]
    pins = {**spec["files"], **data}
    spec["files"] = {w: pins[w] for w in [*spec["wheels"], *spec["support"]]}
    return spec


def fetch(folder):
    for name, pin in read(PINS).items():
        loc = urlparse(pin["url"])
        require(
            name == Path(name).name == Path(loc.path).name
            and name.startswith("pandas-")
            and name.endswith(".whl")
            and loc.scheme == "https"
            and loc.netloc == "files.pythonhosted.org"
            and 0 < pin["size"] < 30_000_000,
            "unexpected patch input",
        )
        path = folder / name
        if not path.exists():
            with tempfile.TemporaryDirectory(dir=folder) as temp:
                staged = Path(temp) / name
                with urlopen(pin["url"], timeout=120) as conn:  # nosec B310 - pinned PyPI HTTPS only
                    require(conn.geturl() == pin["url"], "unexpected redirect")
                    staged.write_bytes(conn.read(pin["size"] + 1))
                verify_file(staged, pin)
                os.link(staged, path)
        verify_file(path, pin)


def recount(earlier, folder):
    prior = follow_up.verify(earlier)
    result = {}
    for key in SERIES:
        records = []
        for seed in SEEDS:
            spec = plan(key, seed)
            doc = follow_up.validate(spec, read(folder / f"{key}-{seed}.json"))
            old = read(earlier / f"{key}-{seed}.json")
            require(
                doc["fixture_sha256"] == old["fixture_sha256"],
                "different fixture bytes",
            )
            records.append(doc)
        extra = []
        for i, w in enumerate(plan(key, SEEDS[0])["wheels"]):
            observed = [[r for r in record["rows"] if r[0] == i] for record in records]
            counts = [sum(r[2] != 0 for r in rows) for rows in observed]
            values = [v[3] for rows in observed for v in rows]
            unique = {canonical(v): v for v in values}
            extra.append(
                dict(
                    version=w.split("-")[1],
                    failures_out_of_five=counts,
                    details=[unique[k] for k in sorted(unique)],
                    stable=counts in ([0, 0], [5, 5]) and len(unique) == 1,
                )
            )
        require(extra[0] == prior[key][0], "pre-incident check changed across studies")
        seq = prior[key][-2:] + extra[1:]
        require(
            [v["version"] for v in seq] == [f"{SERIES[key]}.{j}" for j in range(5)],
            "maintenance order",
        )
        result[key] = dict(
            reference=extra[0],
            versions=seq,
            stable=all(v["stable"] for v in seq),
            passing=[
                v["version"]
                for v in seq
                if v["stable"] and v["failures_out_of_five"] == [0, 0]
            ],
        )
    return result


def verify(earlier, folder):
    require(
        set(p.name for p in folder.iterdir())
        == {"summary.json"} | {f"{k}-{s}.json" for k in SERIES for s in SEEDS},
        "incomplete patches",
    )
    result = recount(earlier, folder)
    require(
        canonical(result) == canonical(read(folder / "summary.json")),
        "patch recount differs",
    )
    return result


def run(cache, earlier, output):
    follow_up.verify(earlier)
    output.mkdir(parents=True, exist_ok=False)
    for seed in SEEDS:
        for key in SERIES:
            spec = plan(key, seed)
            try:
                for name, pin in spec["files"].items():
                    verify_file(cache / name, pin)
                doc = follow_up.acquire(cache, spec)
            except Exception as exc:
                write(
                    output / f"{key}-{seed}.blocked.json",
                    dict(status="BLOCKED", family=key, seed=seed, error=str(exc)),
                )
                raise
            write(output / f"{key}-{seed}.json", doc)
            print(seed, key, len(doc["rows"]), flush=True)
    write(output / "summary.json", recount(earlier, output))
    verify(earlier, output)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    sub = cli.add_subparsers(dest="action", required=True)
    for mode in ("fetch", "verify", "run"):
        cmd = sub.add_parser(mode)
        if mode != "verify":
            cmd.add_argument("inputs", type=Path)
        if mode != "fetch":
            cmd.add_argument("earlier", type=Path)
            cmd.add_argument("output", type=Path)
    opt = cli.parse_args()
    if opt.action == "run":
        run(opt.inputs, opt.earlier, opt.output)
    elif opt.action == "fetch":
        fetch(opt.inputs)
        print("Verified six maintenance wheels")
    else:
        verify(opt.earlier, opt.output)
        print("Verified the maintenance series")
