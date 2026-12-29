"""Acquire and verify the paired-release experiment in a separate directory."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import subprocess
import sys

from radar_v2.acquire import SEEDS
from radar_v2.engine import require_image
from radar_v2.files import require
from .acquire import acquire, inputs
from .analysis import report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    cmd = parser.add_subparsers(dest="action", required=True)
    for action in ("fetch", "verify-inputs", "acquire", "report", "verify", "run"):
        sub = cmd.add_parser(action)
        if action in ("fetch", "verify-inputs", "acquire", "run"):
            sub.add_argument("--inputs", required=True, type=Path)
        if action in ("fetch", "verify-inputs"):
            sub.add_argument("--images", action="store_true")
        if action == "acquire":
            sub.add_argument("--seed", type=int, required=True, choices=SEEDS)
        if action in ("acquire", "report", "verify", "run"):
            sub.add_argument("--results", required=True, type=Path)
    args = parser.parse_args()
    action = args.action
    try:
        if action in ("fetch", "verify-inputs"):
            lock = inputs(args.inputs, fetch=action == "fetch")
            if args.images:
                require_image(lock["image"], pull=action == "fetch")
            status = "VERIFIED"
        elif action == "acquire":
            acquire(args.inputs, args.results, args.seed)
            status = "COMPLETED"
        else:
            if action == "run":
                require(
                    not args.results.exists() or not list(args.results.iterdir()),
                    "use a new transfer directory",
                )
                for seed in SEEDS:
                    acquire(args.inputs, args.results, seed)
                report(args.results)
            status = report(args.results, verify=action != "report")
    except (
        ValueError,
        OSError,
        TypeError,
        KeyError,
        IndexError,
        subprocess.SubprocessError,
    ) as exc:
        print(
            json.dumps(dict(status="BLOCKED", reason=str(exc)[:1550])), file=sys.stderr
        )
        return 2
    print(json.dumps(dict(status=status)))
    return 2 if status == "BLOCKED_INTERPRETATION" else 0


if __name__ == "__main__":
    raise SystemExit(main())
