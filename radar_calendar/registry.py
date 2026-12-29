"""Prepare and reconstruct an npm calendar sample by publication time."""

from __future__ import annotations

import argparse
import base64
from datetime import datetime, timezone
import hashlib
import os
from pathlib import Path
import re
import tempfile
from urllib.request import urlopen

from radar_v2 import files
from . import COMPILER, PACKAGES, YEARS

HERE = Path(__file__).resolve().parent
PINS = HERE / "inputs.json"
ORIGIN = "https://registry.npmjs.org/"
STABLE = re.compile(r"(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)")
COMPONENTS = (COMPILER, *PACKAGES)


def select(timeline):
    finals = {
        k: datetime.fromisoformat(t.replace("Z", "+00:00"))
        for k, t in timeline.items()
        if STABLE.fullmatch(k)
    }
    return [
        max(
            (
                k
                for k, t in finals.items()
                if t < datetime(y + 1, 1, 1, tzinfo=timezone.utc)
            ),
            key=lambda k: tuple(map(int, k.split("."))),
        )
        for y in YEARS
    ]


def filename(pkg, version):
    files.require(
        pkg in COMPONENTS and STABLE.fullmatch(version), "unexpected registry package"
    )
    return f"{pkg}-{version}.tgz"


def url(pkg, version):
    return ORIGIN + pkg + "/-/" + filename(pkg, version)


def download(url, limit):
    with urlopen(url, timeout=140) as response:
        files.require(response.geturl() == url, "registry redirect")
        payload = response.read(limit + 1)
    files.require(0 < len(payload) <= limit, "registry file size")
    return payload


def compile_lock(metadata):
    """Select from the registry snapshot before any compiler trials."""
    result = dict(years=list(YEARS), timelines={}, selected={}, artifacts={})
    for name in COMPONENTS:
        data = metadata[name]
        timeline = {
            v: data["time"][v]
            for v in data["versions"]
            if STABLE.fullmatch(v) and data["time"][v] < f"{YEARS[-1] + 1}-01-01"
        }
        versions = select(timeline)
        result["timelines"][name] = timeline
        result["selected"][name] = versions
        for v in sorted(set(versions)):
            meta = data["versions"][v]
            dist = meta["dist"]
            files.require(
                meta["name"] == name
                and meta["version"] == v
                and dist["tarball"] == url(name, v)
                and not meta.get("dependencies")
                and not meta.get("peerDependencies")
                and not meta.get("optionalDependencies"),
                "manifest requires review",
            )
            result["artifacts"][filename(name, v)] = dict(
                package=name,
                version=v,
                published=timeline[v],
                origin=dist["tarball"],
                integrity=dist["integrity"],
                deprecated=meta.get("deprecated"),
                types=meta.get("types") or meta.get("typings"),
                license=meta.get("license"),
            )
    return result


def verify(raw, pin):
    expected = "sha512-" + base64.b64encode(hashlib.sha512(raw).digest()).decode()
    files.require(
        expected == pin["integrity"]
        and len(raw) == pin.get("size", len(raw))
        and ("sha256" not in pin or hashlib.sha256(raw).hexdigest() == pin["sha256"]),
        "npm archive integrity",
    )


def materialize(data, folder, fetch=False, initialize=False):
    if fetch:
        folder.mkdir(parents=True, exist_ok=True)
    for name, pin in data["artifacts"].items():
        pkg, v = pin["package"], pin["version"]
        files.require(
            name == filename(pkg, v) and pin["origin"] == url(pkg, v), "package URL"
        )
        path = folder / name
        if not path.exists() and fetch:
            raw = download(url(pkg, v), 25_000_000)
            verify(raw, pin)
            with tempfile.TemporaryDirectory(dir=folder) as temp:
                staged = Path(temp) / name
                staged.write_bytes(raw)
                os.link(staged, path)
        files.require(
            path.is_file()
            and not path.is_symlink()
            and path.stat().st_size <= 25_000_000,
            "npm file missing or too large",
        )
        raw = path.read_bytes()
        verify(raw, pin)
        if initialize:
            pin.update(size=len(raw), sha256=hashlib.sha256(raw).hexdigest())
        files.verify_file(path, pin)
    return data


def lock():
    data = files.read(PINS)
    files.require(
        data["years"] == list(YEARS)
        and set(data["timelines"]) == set(data["selected"]) == set(COMPONENTS),
        "unexpected calendar sample",
    )
    expected = set()
    for pkg, dates in data["timelines"].items():
        versions = select(dates)
        files.require(versions == data["selected"][pkg], "annual selection mismatch")
        for version in versions:
            name = filename(pkg, version)
            expected.add(name)
            item = data["artifacts"][name]
            files.require(
                item["origin"] == url(pkg, version)
                and item["package"] == pkg
                and item["version"] == version
                and item["published"] == dates[version]
                and item["integrity"].startswith("sha512-")
                and len(item["sha256"]) == 64
                and 0 < item["size"] <= 25_000_000,
                "calendar archive pin",
            )
    files.require(set(data["artifacts"]) == expected, "archive inventory")
    return data


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("cache", type=Path)
    cli.add_argument(
        "--reconstruct", type=Path, help="write a separate lock using current metadata"
    )
    args = cli.parse_args()
    if args.reconstruct:
        metadata = {
            key: files.decode(download(ORIGIN + key, 50_000_000)) for key in COMPONENTS
        }
        data = compile_lock(metadata)
        materialize(data, args.cache, fetch=True, initialize=True)
        files.write(args.reconstruct, data)
    else:
        data = materialize(lock(), args.cache, fetch=True)
    print("Verified", len(data["artifacts"]), "npm archives")
