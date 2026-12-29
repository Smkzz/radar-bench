"""Reproduce the intervention study from the source checkout."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import subprocess
import sys

from . import SUITE
from .acquire import SEEDS, acquire, panel
from .analysis import report, verify, panel_report
from .design import matrix
from .engine import require_image
from .files import Blocked, inputs, lock, require, read, sha, HERE
from .learned import model_inputs, learn
from .replay import replay, verify_policy, unpack


def parser():
    top = argparse.ArgumentParser(description=__doc__)
    top.add_argument("--version", action="version", version=SUITE)
    sub = top.add_subparsers(dest="action", required=True)
    sub.add_parser("describe", help="show the family list and input inventory")
    for action in (
        "fetch",
        "verify-inputs",
        "acquire",
        "replay",
        "learn",
        "report",
        "verify",
        "external",
        "run",
    ):
        cmd = sub.add_parser(action)
        if action in ("fetch", "verify-inputs", "acquire", "run"):
            cmd.add_argument("--inputs", required=True, type=Path)
        if action in ("learn", "run"):
            cmd.add_argument("--model-dir", required=True, type=Path)
        if action in ("fetch", "verify-inputs"):
            cmd.add_argument("--model-dir", type=Path)
            cmd.add_argument("--images", action="store_true")
        if action in ("acquire", "run"):
            cmd.add_argument("--workers", type=int, default=2, choices=range(1, 5))
        if action in ("acquire", "replay", "external"):
            cmd.add_argument("--seed", type=int, required=True, choices=SEEDS)
        if action not in ("fetch", "verify-inputs"):
            cmd.add_argument("--results", type=Path, required=True)
        if action == "external":
            cmd.add_argument("--image", required=True)
            cmd.add_argument("--out", required=True, type=Path)
            cmd.add_argument("command", nargs=argparse.REMAINDER)
    return top


def execute(args):
    action = args.action
    if action == "describe":
        spec = lock()
        return dict(
            suite=SUITE,
            families={k: t["component"] for k, t in spec["families"].items()},
            artifact_count=len(spec["artifacts"]),
            manifest=sha(HERE / "inputs.json"),
            protocol=sha(HERE / "PROTOCOL.md"),
            seeds=SEEDS,
            acquisition="fresh processes",
            evaluation="offline replay",
        )
    if action in ("fetch", "verify-inputs"):
        fetch = action == "fetch"
        data = inputs(args.inputs, fetch=fetch)
        images = []
        if args.images:
            images = [
                require_image(img, pull=fetch)
                for img in sorted(
                    {data["runner_image"]}
                    | {v["image"] for v in data["families"].values()}
                )
            ]
        n = (
            len(model_inputs(args.model_dir, fetch=fetch)["files"])
            if args.model_dir
            else 0
        )
        return dict(
            status="VERIFIED",
            artifacts=len(data["artifacts"]),
            model_files=n,
            images=images,
        )
    folder = args.results
    if action == "external":
        command = args.command[1:] if args.command[:1] == ["--"] else args.command
        require(
            command and not args.out.exists(),
            "use a fresh output and provide a candidate command",
        )
        require(
            not args.out.resolve().is_relative_to(folder.resolve()),
            "write external receipts outside the sealed results",
        )
        rows_path = folder / f"replay-{args.seed}" / "deck.json"
        require(rows_path.is_file(), "prepare the reference deck with replay first")
        replay(folder, args.seed, external=(args.image, command), path=args.out)
        rows = read(rows_path)
        observed = matrix(panel(folder, args.seed))
        doc = verify_policy(unpack(args.out), "external", rows, observed, args.seed)
        results = {}
        for part in ("compatibility", "historical"):
            keys = [
                k for k, item in lock()["families"].items() if item["panel"] == part
            ]
            results[part] = panel_report(
                rows, {"external": doc}, observed, keys, args.seed
            )["policies"]["external"]["metrics"]
        return {"status": "COMPLETED", "mode": "offline-replay", "panels": results}
    if action == "run":
        require(
            not folder.exists() or not list(folder.iterdir()),
            "run requires a new or empty results directory",
        )
        model_inputs(args.model_dir)
        for seed in SEEDS:
            acquire(args.inputs, folder, seed, args.workers)
            replay(folder, seed)
        learn(args.model_dir, folder, folder / "model.json")
        report(folder)
        return {"status": verify(folder)}
    if action == "acquire":
        acquire(args.inputs, folder, args.seed, args.workers)
    elif action == "replay":
        replay(folder, args.seed)
    elif action == "learn":
        learn(args.model_dir, folder, folder / "model.json")
    elif action == "report":
        return {"status": report(folder)}
    elif action == "verify":
        return {"status": verify(folder)}
    return {"status": "COMPLETED"}


def main():
    args = parser().parse_args()
    try:
        result = execute(args)
    except (
        Blocked,
        OSError,
        ValueError,
        TypeError,
        KeyError,
        IndexError,
        subprocess.SubprocessError,
    ) as exc:
        print(
            json.dumps({"status": "BLOCKED", "reason": str(exc)[:1550]}),
            file=sys.stderr,
        )
        return 2
    print(json.dumps(result, sort_keys=True, indent=2))
    return 2 if result.get("status") == "BLOCKED_INTERPRETATION" else 0


if __name__ == "__main__":
    raise SystemExit(main())
