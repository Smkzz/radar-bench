"""One isolated compiler installation and all unique releases of one library."""

from __future__ import annotations

import hashlib
import itertools
import json
import os
import random
import sys
import time

EXAMPLES = {
    "zod": """import { z } from "zod";
const result: number = z.number().parse(42);
""",
    "immer": """import { produce } from "immer";
const updated = produce({ count: 41 }, draft => { draft.count += 1; });
const result: number = updated.count;
""",
    "ts-pattern": """import { match } from "ts-pattern";
const input: number = 42;
const result: number = match(input).with(42, n => n).otherwise(() => 0);
""",
    "superstruct": """import { create, number } from "superstruct";
const result: number = create(42, number());
""",
}
CONTROL = "export const sentinel: string = 42;\n"


def schedule(spec):
    order = list(itertools.product(range(len(spec["libraries"])), range(2), range(5)))
    random.Random(f"annual/{spec['name']}/{spec['compiler']}/{spec['seed']}").shuffle(
        order
    )
    return order


def run(spec):
    sys.path.insert(0, "/runtime")
    from worker import WORK, CACHE, unpack, command, check

    for name, pin in spec["inputs"].items():
        raw = (CACHE / name).read_bytes()
        check(
            len(raw) == pin["size"]
            and hashlib.sha256(raw).hexdigest() == pin["sha256"],
            "locked input differs",
        )
    unpack(CACHE / spec["node"], WORK, node=True)
    unpack(CACHE / spec["compiler"], WORK / "compiler")
    package = spec["name"]
    compiler = spec["inputs"][spec["compiler"]]["version"]
    for i, archive in enumerate(spec["libraries"]):
        root = WORK / str(i)
        unpack(CACHE / archive, root / "node_modules" / package)
        (root / "example.ts").write_text(EXAMPLES[package])
        (root / "control.ts").write_text(CONTROL)
    trials = []
    for i, context, trial in schedule(spec):
        version = spec["inputs"][spec["libraries"][i]]["version"]
        p = command(
            [
                str(WORK / "bin/node"),
                "--max-old-space-size=896",
                "/runtime/compile.js",
                str(WORK / str(i)),
                compiler,
                package,
                version,
                str(context),
            ],
            120,
        )
        check(
            p.returncode == 0 and 1 < len(p.stdout) < 60000,
            f"{package}/{version}/{compiler}/{context}/{trial} exit {p.returncode} "
            + p.stderr.decode("utf8", "replace")[-950:],
        )
        trials.append(
            [
                i,
                context,
                trial,
                json.loads(p.stdout),
                hashlib.sha256(p.stderr).hexdigest(),
            ]
        )
    return trials


if __name__ == "__main__":
    start = time.monotonic()
    os.umask(0o022)
    trials = run(json.load(sys.stdin))
    print(json.dumps(dict(rows=trials, seconds=round(time.monotonic() - start, 3))))
