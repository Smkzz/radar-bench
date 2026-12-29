"""Content-pinned inputs and append-only receipts for the intervention study."""

from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import tempfile
from typing import Any
from urllib.parse import urlparse
from urllib.request import urlopen

HERE = Path(__file__).resolve().parent
REGISTRIES = {"nodejs.org", "registry.npmjs.org", "files.pythonhosted.org"}


class Blocked(ValueError):
    """The evidence contract failed before the run could be scored."""


def require(condition: object, reason: str) -> None:
    if not condition:
        raise Blocked(reason)


def _unique(items: list[tuple[str, Any]]) -> dict[str, Any]:
    obj = dict(items)
    require(len(obj) == len(items), "duplicate JSON key")
    return obj


def _invalid(token: str) -> None:
    raise Blocked(f"non-finite JSON value {token}")


def decode(payload: str | bytes) -> Any:
    return json.loads(payload, object_pairs_hook=_unique, parse_constant=_invalid)


def canonical(value: Any) -> bytes:
    return json.dumps(
        value, ensure_ascii=True, allow_nan=False, sort_keys=True, separators=(",", ":")
    ).encode()


def digest(value: Any) -> str:
    return hashlib.sha256(canonical(value)).hexdigest()


def read(path: Path) -> Any:
    return decode(path.read_bytes())


def sha(path: Path) -> str:
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def write(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    data = json.dumps(value, indent=2, allow_nan=False, sort_keys=True) + "\n"
    with path.open("x", encoding="utf-8") as file:
        file.write(data)


def source_hashes() -> dict[str, str]:
    return {
        p.name: sha(p)
        for p in sorted(HERE.iterdir())
        if p.suffix in {".js", ".py", ".json"}
        or p.name in {"PROTOCOL.md", "IMPLEMENTATION.md"}
    }


def lock() -> dict[str, Any]:
    data = read(HERE / "inputs.json")
    files = data["artifacts"]
    chosen = {data["node"]}
    require(len(data["families"]) == 13, "unexpected family count")
    for group in data["families"].values():
        old, new = group["versions"]
        require(
            files[old]["project"] == files[new]["project"] == group["component"]
            and old != new,
            "component pair",
        )
        chosen.update([old, new, *group["support"]])
    require(set(files) == chosen, "unreferenced or missing artifact")
    for name, file in files.items():
        url = urlparse(file["url"])
        require(
            Path(name).name == name
            and name not in {".", ".."}
            and url.scheme == "https"
            and url.netloc in REGISTRIES,
            "unexpected artifact origin",
        )
        require(
            0 < file["size"] <= 150_000_000 and len(file["sha256"]) == 64,
            "invalid artifact record",
        )
    return data


def verify_file(path: Path, record: dict[str, Any]) -> None:
    require(
        path.is_file()
        and not path.is_symlink()
        and path.stat().st_size == record["size"]
        and sha(path) == record["sha256"],
        f"missing or incorrect input {path.name}",
    )


def inputs(directory: Path, *, fetch: bool = False) -> dict[str, Any]:
    data = lock()
    if fetch:
        directory.mkdir(parents=True, exist_ok=True)
    for name, record in data["artifacts"].items():
        path = directory / name
        if not path.exists() and fetch:
            with tempfile.TemporaryDirectory(dir=directory) as folder:
                staged = Path(folder) / name
                remaining = record["size"]
                with (
                    urlopen(record["url"], timeout=120) as remote,
                    staged.open("xb") as target,
                ):
                    require(
                        urlparse(remote.geturl()).netloc in REGISTRIES,
                        "unexpected distribution source",
                    )
                    while chunk := remote.read(1024 * 1024):
                        remaining -= len(chunk)
                        require(remaining >= 0, "artifact larger than lock")
                        target.write(chunk)
                verify_file(staged, record)
                os.link(staged, path)
        verify_file(path, record)
    return data
