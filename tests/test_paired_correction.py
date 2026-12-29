"""Audit the scope of the 2.0 correction independently of an actual acquisition."""

import itertools
from pathlib import Path

import pytest

from radar_v2 import SUITE, worker
from radar_v2.files import Blocked, lock
from scripts.replication import interventions, previous


def test_audit_matches_real_client_switches():
    for key, work, cell in itertools.product(
        lock()["families"], worker.WORKLOADS, worker.CELLS
    ):
        c, d, e = map(int, cell)
        legacy = worker.deployment(work, c, e)["call"] == "legacy"
        assert previous.affected(key, work, cell) == (
            key == "J03" and d == 0 and legacy
        )


def fake_tables(seed):
    tables = {}
    for family in lock()["families"]:
        a, b = [], []
        for work, cell, trial in worker.schedule(seed, family):
            token = worker.draw(seed, family, work, cell, trial)
            correct = interventions.predicted_exit(family, work, cell, token)
            c, d, e = map(int, cell)
            enabled = worker.deployment(work, c, e)["call"] == "legacy"
            old = 42 if family == "J03" and not d and enabled else correct
            for lane, code in ((a, old), (b, correct)):
                lane.append([work, cell, trial, code, token, None])
        tables["first", family] = dict(suite=previous.LEGACY, inputs="fixed", rows=a)
        tables["new", family] = dict(suite=SUITE, inputs="fixed", rows=b)
    return tables


def test_paired_checks_reject_unplanned_changes(monkeypatch):
    seed = 271828
    tables = fake_tables(seed)
    monkeypatch.setattr(previous, "read", lambda path: tables[path.parts[0], path.stem])

    def recount():
        return previous.deviations(Path("first"), seed, Path("new"))

    doc = recount()
    assert (
        doc["inconsistent_exit_codes"] == 90 and doc["different_binary_outcome"] == 70
    )
    assert len(doc["unexpected_failures"]) == 14 and doc["processes"] == 6240
    untouched = tables["new", "P02"]["rows"][3]
    for index, value in [(0, "unknown"), (2, 7), (3, -1), (4, "altered")]:
        original = untouched[index]
        untouched[index] = value
        with pytest.raises(Blocked, match="exit or trial identity"):
            recount()
        untouched[index] = original
    tables["new", "P02"]["inputs"] = "other"
    with pytest.raises(Blocked, match="not a paired comparison"):
        recount()


def test_original_cannot_be_substituted_for_corrected_data(monkeypatch):
    seed = 314159
    tables = fake_tables(seed)
    monkeypatch.setattr(previous, "read", lambda path: tables[path.parts[0], path.stem])
    with pytest.raises(Blocked, match="not a paired comparison"):
        previous.deviations(Path("first"), seed, Path("first"))
    tables["first", "J01"]["rows"][0][3] = 99
    with pytest.raises(Blocked, match="unexplained original outcome"):
        previous.deviations(Path("first"), seed)


@pytest.mark.parametrize("seed", [271828, 314159])
def test_legacy_float_reproduction_requires_both_exact_endpoints(seed):
    import math

    from scripts.replication import legacy_numbers as numbers

    differences = [1 - 0.7] * 8
    # Match the nonconstant lower endpoint without reading research records.
    differences[2] = 0.6 - 0.5
    current = numbers.endpoints(differences, seed, sum)
    expected = numbers.endpoints(differences, seed, math.fsum)
    assert expected == [0.22500000000000003, 0.30000000000000004]
    native = {"family_differences": differences, "bootstrap_95": current}
    recorded = {"bootstrap_95": expected}
    assert numbers.check_bootstrap(native, recorded, seed) == expected
    changed = {"bootstrap_95": [math.nextafter(expected[0], 0), expected[1]]}
    with pytest.raises(Blocked, match="archived bootstrap"):
        numbers.check_bootstrap(native, changed, seed)
    with pytest.raises(Blocked, match="native bootstrap"):
        numbers.check_bootstrap(dict(native, bootstrap_95=[0.0, 0.3]), recorded, seed)
