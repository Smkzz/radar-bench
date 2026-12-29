"""Reproduce the two archived float sums exactly on Python 3.11.

The 2.0 report was written with Python 3.12. Its compensated float sum
moves the lower bootstrap endpoint by one ULP on this dataset. Preserve
both native and published calculations. No tolerance or rounding is used.
"""

import math
import random
import sys

from radar_v2 import analysis
from radar_v2.files import canonical, read, require


def endpoints(differences, seed, add):
    n = len(differences)
    rng = random.Random(seed)  # nosec B311 - reproduce the fixed bootstrap
    values = sorted(add(rng.choices(differences, k=n)) / n for _ in range(10_000))
    return [values[249], values[9749]]


def check_bootstrap(native, recorded, seed):
    differences = native["family_differences"]
    require(
        native["bootstrap_95"] == endpoints(differences, seed, sum),
        "native bootstrap disagrees",
    )
    reference = endpoints(differences, seed, math.fsum)
    require(recorded["bootstrap_95"] == reference, "archived bootstrap disagrees")
    return reference


def verify(main):
    if sys.version_info[:2] != (3, 11):
        return analysis.verify(main)
    saved = read(main / "report.json")
    actual = analysis.results(main)
    for seed in (271828, 314159):

        def contrast(report):
            panel = report["acquisitions"][str(seed)]["compatibility"]
            return panel["paired_full_minus"]["fixed_four"]

        native = contrast(actual)
        native["bootstrap_95"] = check_bootstrap(native, contrast(saved), seed)
    require(canonical(saved) == canonical(actual), "original report disagrees")
    return actual["status"]
