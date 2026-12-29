"""Measure effective process limits inside every referenced Linux/amd64 image."""

from __future__ import annotations

import json

from radar_v2.engine import isolated, execute, limits
from radar_v2.files import lock, require

PROBE = """
import resource as r, os, json
values = [r.getrlimit(i) for i in [r.RLIMIT_AS,r.RLIMIT_CPU,r.RLIMIT_NPROC]]
print(json.dumps([values,len(os.sched_getaffinity(0)),os.geteuid()]))
"""


def measure():
    data = lock()
    for m, c, seconds in [(3072, 1, 3600), (768, 1, 900), (4608, 2, 1200)]:
        images = (
            {item["image"] for item in data["families"].values()}
            if m == 3072
            else {data["runner_image"]}
        )
        for image in sorted(images):
            with isolated(
                image,
                ["python", "-I", "-B", "-c", PROBE],
                {},
                memory=m,
                cores=c,
                seconds=seconds,
                slot=1,
            ) as (container, _):
                raw = json.loads(execute(container, b"", timeout=60))
                expected = [[[m * 1024**2] * 2, [seconds] * 2, [96] * 2], c, 65532]
                require(raw == expected, "process limits differ")
            yield dict(image=image, expected=limits(m, c, seconds), actual=raw)


if __name__ == "__main__":
    for observation in measure():
        print(json.dumps(observation), flush=True)
