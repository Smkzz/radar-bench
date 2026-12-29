"""Execute or verify the annual TypeScript control panel from a source checkout."""

from __future__ import annotations

import argparse
from pathlib import Path

from .acquire import acquire
from .analysis import report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action", required=True)
    for mode in ("run", "verify"):
        command = sub.add_parser(mode)
        if mode == "run":
            command.add_argument("inputs", type=Path)
            command.add_argument("archives", type=Path)
            command.add_argument("--workers", type=int, choices=(1, 2, 3, 4), default=2)
        command.add_argument("directory", type=Path)
    args = parser.parse_args()
    if args.action == "run":
        acquire(args.inputs, args.archives, args.directory, args.workers)
        report(args.directory)
    decision = report(args.directory, verify=True)
    print(decision)
    return int(decision != "FINITE_CALENDAR_ONLY")


if __name__ == "__main__":
    raise SystemExit(main())
