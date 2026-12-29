"""Blinded JSONL replay against already acquired, sealed treatment outcomes."""

from __future__ import annotations

from contextlib import contextmanager
import gzip
import os
from pathlib import Path
import selectors
import shutil
import subprocess
import tempfile
import time

from . import SUITE, policy
from .design import (
    QUERIES,
    RELATIONS,
    DESKS,
    SINGLES,
    deck,
    validate_deck,
    reply,
    start,
    public_manifests,
    shuffle_control,
    matrix,
)
from .engine import isolated, limits, check_identity
from .files import (
    HERE,
    Blocked,
    canonical,
    decode,
    digest,
    lock,
    require,
    sha,
    write,
    read,
)
from .acquire import panel

LIMIT = 4096


def parse_step(row, message, seen):
    require(
        type(message) is dict
        and set(message) == {"id", "relation", "desk", "next"}
        and message["id"] == row[0],
        "invalid or unbound decision",
    )
    verdict, owner, query = message["relation"], message["desk"], message["next"]
    require(type(verdict) is str and verdict in RELATIONS, "unknown relation")
    require(
        owner is None or (verdict in SINGLES and owner in DESKS),
        "unsupported output shape",
    )
    require(
        query is None
        or (query in QUERIES and query not in seen and len(seen) < len(QUERIES)),
        "request missing, repeated, or over budget",
    )
    return verdict, owner, query


def interact(row, manifest, matrices, step, shuffle=None):
    """A provisional answer precedes each request. Receipt binds the exact stream."""
    packet = start(row, manifest)
    replies = []
    transcript = []
    evidence = {}
    while True:
        response = step(packet, evidence)
        verdict, owner, query = parse_step(row, response, evidence)
        transcript.append([packet, response])
        replies.append([verdict, owner, query])
        if query is None:
            return [replies, digest(transcript)]
        packet = reply(row, query, matrices, shuffle)
        evidence[query] = packet["value"]


@contextmanager
def client(container, timeout=900):
    """Synchronous bounded messages with an overall deadline including shutdown."""
    deadline = time.monotonic() + timeout
    with tempfile.TemporaryFile() as err:
        proc = subprocess.Popen(
            ["docker", "start", "-ai", container],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=err,
            bufsize=0,
        )
        try:
            with selectors.DefaultSelector() as selector:
                selector.register(proc.stdout, selectors.EVENT_READ)
                os.set_blocking(proc.stdout.fileno(), False)

                def exchange(packet, _):
                    payload = canonical(packet) + b"\n"
                    require(len(payload) <= LIMIT, "oversize packet")
                    require(
                        proc.stdin.write(payload) == len(payload), "incomplete write"
                    )
                    buf = bytearray()
                    while b"\n" not in buf:
                        remain = deadline - time.monotonic()
                        require(
                            remain > 0 and selector.select(timeout=remain),
                            "candidate timeout",
                        )
                        block = os.read(proc.stdout.fileno(), LIMIT + 1)
                        require(block, "candidate EOF")
                        buf.extend(block)
                        require(
                            len(buf) <= LIMIT and err.tell() < 1_000_000,
                            "candidate output limit",
                        )
                    require(
                        buf.count(b"\n") == 1 and buf.endswith(b"\n"),
                        "unexpected extra decision",
                    )
                    return decode(bytes(buf))

                yield exchange
                proc.stdin.close()
                require(
                    proc.wait(timeout=max(0.1, min(30, deadline - time.monotonic())))
                    == 0,
                    "candidate did not exit successfully",
                )
                require(
                    not proc.stdout.read(1) and err.tell() < 1_000_000,
                    "output after terminal",
                )
        finally:
            if proc.poll() is None:
                proc.kill()
                proc.wait(timeout=10)
            proc.stdin.close()
            proc.stdout.close()


def pack(path, doc):
    with path.open("xb") as f:
        f.write(gzip.compress(canonical(doc), compresslevel=9, mtime=0))


def unpack(path):
    return decode(gzip.decompress(path.read_bytes()))


def simulation(key, row, manifest, matrices, shuffle):
    visible = start(row, manifest)

    def step(_, answers):
        verdict, desk, query = policy.decide(key, visible, answers)
        return {"id": row[0], "relation": verdict, "desk": desk, "next": query}

    routing = shuffle if key == "shuffled" else None
    return interact(row, manifest, matrices, step, routing)


def run_policy(key, rows, matrices, seed, *, external=None):
    """Execute either the published standalone script or an external digest-pinned image."""
    manifest = public_manifests()
    shuffle = shuffle_control(manifest, seed) if key == "shuffled" else None
    with tempfile.TemporaryDirectory(prefix="radar-policy-") as directory:
        if external is None:
            require(key in policy.POLICIES, "unknown reference method")
            path = Path(directory)
            path.chmod(0o755)
            shutil.copyfile(HERE / "policy.py", path / "policy.py")
            (path / "policy.py").chmod(0o444)
            mounts = {"/agent": path}
            image = lock()["runner_image"]
            command = ["python", "-I", "-B", "-u", "/agent/policy.py", key]
        else:
            require(key == "external", "external policy identity")
            image, command = external
            mounts = {}
        with isolated(image, command, mounts, memory=768, seconds=900) as (
            name,
            image_id,
        ):
            with client(name) as step:
                histories = [
                    interact(row, manifest, matrices, step, shuffle) for row in rows
                ]
    return dict(
        suite=SUITE,
        status="COMPLETED",
        seed=seed,
        policy=key,
        mode="offline-replay",
        observations=digest(matrices),
        deck=digest(rows),
        network="none",
        limits=limits(768, 1, 900),
        cleanup="verified",
        policy_source=sha(HERE / "policy.py") if external is None else None,
        image=image,
        image_id=image_id,
        command=command,
        histories=histories,
    )


def verify_policy(doc, key, rows, matrices, seed):
    require(
        doc["suite"] == SUITE
        and doc["status"] == "COMPLETED"
        and doc["mode"] == "offline-replay"
        and doc["seed"] == seed
        and doc["policy"] == key,
        "invalid replay identity",
    )
    require(
        doc["observations"] == digest(matrices) and doc["deck"] == digest(rows),
        "unbound replay",
    )
    require(
        doc["network"] == "none"
        and doc["cleanup"] == "verified"
        and canonical(doc["limits"]) == canonical(limits(768, 1, 900)),
        "unverified replay",
    )
    check_identity(doc["image"], doc["image_id"])
    require(
        type(doc["command"]) is list
        and doc["command"]
        and all(type(arg) is str for arg in doc["command"]),
        "missing process command",
    )
    require(len(doc["histories"]) == len(rows), "sparse replay")
    manifest = public_manifests()
    shuffle = shuffle_control(manifest, seed)
    if key != "external":
        require(
            key in policy.POLICIES
            and doc["image"] == lock()["runner_image"]
            and doc["policy_source"] == sha(HERE / "policy.py")
            and doc["command"] == ["python", "-I", "-B", "-u", "/agent/policy.py", key],
            "policy drift",
        )
    for row, history in zip(rows, doc["histories"], strict=True):
        if key == "external":
            require(
                len(history) == 2 and 1 <= len(history[0]) <= 10,
                "invalid external history",
            )
            messages = iter(history[0])

            def step(packet, answers):
                answer = next(messages, None)
                require(
                    answer is not None and len(answer) == 3, "missing external terminal"
                )
                return dict(
                    id=packet["id"], relation=answer[0], desk=answer[1], next=answer[2]
                )

            expected = interact(row, manifest, matrices, step)
        else:
            expected = simulation(key, row, manifest, matrices, shuffle)
        require(
            canonical(expected) == canonical(history),
            f"{key} replay differs from the bound inputs",
        )
    return doc


def replay(directory, seed, external=None, path=None):
    matrices = matrix(panel(directory, seed))
    target = directory / f"replay-{seed}"
    target.mkdir(exist_ok=True, parents=True)
    require(not list(target.glob("*.blocked.json")), "blocked replay directory")
    transport = target / "deck.json"
    if not transport.exists():
        write(transport, deck(matrices))
    rows = read(transport)
    validate_deck(rows, matrices)
    for key in ("external",) if external else policy.POLICIES:
        destination = path if external else target / (key + ".json.gz")
        require(destination is not None, "external output required")
        try:
            if destination.exists():
                require(not external, "supply a new external output path")
                verify_policy(unpack(destination), key, rows, matrices, seed)
                continue
            doc = run_policy(key, rows, matrices, seed, external=external)
            verify_policy(doc, key, rows, matrices, seed)
            pack(destination, doc)
            print(seed, key, "verified", len(rows), "episodes", flush=True)
        except (
            KeyError,
            ValueError,
            TypeError,
            OSError,
            subprocess.SubprocessError,
        ) as exc:
            if not external:
                write(
                    target / (key + ".blocked.json"),
                    {"status": "BLOCKED", "policy": key, "reason": str(exc)[:240]},
                )
            raise Blocked(f"{key} failed. No score.") from exc


def load_replays(directory, seed, matrices):
    path = directory / f"replay-{seed}"
    require(
        {p.name for p in path.iterdir()}
        == {"deck.json"} | {k + ".json.gz" for k in policy.POLICIES},
        "missing, blocked, or extra policy",
    )
    rows = read(path / "deck.json")
    validate_deck(rows, matrices)
    return rows, {
        key: verify_policy(unpack(path / (key + ".json.gz")), key, rows, matrices, seed)
        for key in policy.POLICIES
    }
