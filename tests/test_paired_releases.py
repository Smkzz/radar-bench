"""Checks of the prospective transfer design without package execution."""

from __future__ import annotations

import itertools

import pytest

from radar_transfer import analysis, probe, worker, acquire
from radar_v2 import design
from radar_v2.files import Blocked
from scripts.replication import certificate


def test_transfer_inventory_and_factorial_balance():
    info = acquire.lock()
    assert len(info["artifacts"]) == 43
    tables = set()
    for key in info["families"]:
        for seed in acquire.SEEDS:
            index = worker.schedule(key, seed)
            assert len(set(index)) == len(index) == 160
            assert tuple(index) not in tables
            tables.add(tuple(index))
            raw = {"rows": [[*row, 42 if row[1] else 0] for row in index]}
            for i, w in itertools.product(range(3), range(2)):
                table = analysis.cube(raw, i, w)
                assert all(bits == [int(cell[1])] * 5 for cell, bits in table.items())
            with pytest.raises(Blocked):
                analysis.cube({"rows": raw["rows"] * 2}, 0, 0)


def test_open_class_certificates_and_contrasts():
    total = 0
    counts = {"x": 0, "y": 0, "unknown": 0}
    for outputs in itertools.product((0, 1), repeat=8):
        bits = dict(zip(design.CELLS, outputs, strict=True))
        truth = analysis.target(bits)
        counts[truth] += 1
        obs = {s: [v] * 5 for s, v in bits.items()}
        for flip in (False, True):
            result, queries = analysis.decide("certificate", {}, obs, flip)
            assert result == truth
            if truth != "unknown":
                assert len(queries) == 8
            else:
                for i in [0, 1]:
                    assert any(bits[s] != int(s[i]) for s in queries)
            total += len(queries)
    assert counts == {"x": 1, "y": 1, "unknown": 254}
    assert total == 1048
    for axis in (0, 1):
        for cell in design.CELLS:
            seen = {s: [int(s[axis])] * 5 for s in design.CELLS if s != cell}
            assert certificate.next_step(seen) == ("unknown", cell)
            seen[cell] = [0, 0, 1, 1, 0]
            assert certificate.next_step(seen) == ("unknown", None)


def test_error_signatures_are_specific():
    assert probe.classify("T3", False, ImportError("unrelated")) is None
    assert probe.classify("T3", False, DeprecationWarning("x")) is None
    assert probe.classify("T4", True, DeprecationWarning("x")) == "deprecation"
    for k, allowed in probe.EXPECTED.items():
        for typ, text, name in allowed:
            assert probe.classify(k, False, typ(text)) == name
            assert probe.classify(k, False, RuntimeError(text)) is None
            assert probe.classify(k, False, typ("different")) is None


def test_holdout_coverage_and_partial_evidence_are_distinct():
    bits = {s: int(s[0]) for s in design.CELLS}
    one = analysis.score("x", ["000", "111"], "x", bits)
    second = analysis.score("other", list(bits), "x", bits)
    bad = analysis.score("y", ["010", "100"], "x", bits)
    metrics = analysis.measures([one, second, bad])
    assert metrics["accuracy"]["n"] == 1
    assert metrics["template_coverage"]["n"] == 2
    assert metrics["complete_evidence"]["n"] == 0
    assert metrics["unqueried_errors"] == analysis.fraction(2, 12)
    assert metrics["wrong_side"] == analysis.fraction(1, 3)
    assert metrics["false_single"]["value"] is None


def test_panel_disagreement_prevents_transfer_score(monkeypatch, tmp_path):
    def generate(_, seed):
        data = {}
        for key in acquire.FAMILIES:
            rows = [
                [*r, int(r[1]) * 42, "ok" if not r[1] else "deprecation"]
                for r in worker.schedule(key, seed)
            ]
            if seed == acquire.SEEDS[1] and key == "T1":
                rows[0][5] = 42 - rows[0][5]
            data[key] = {"rows": rows}
        return data

    monkeypatch.setattr(analysis, "panel", generate)
    result = analysis.results(tmp_path)
    assert result["status"] == "BLOCKED_INTERPRETATION" and result["instability"]
    assert "methods" not in result


def test_wrap_only_the_measured_promoted_warning():
    exc = SystemError(probe.WRAPPER)
    assert probe.classify("T3", True, exc) is None
    exc.__cause__ = DeprecationWarning(probe.CAUSE)
    assert probe.classify("T3", True, exc) == "wrapped_deprecation"
    assert probe.classify("T3", False, exc) is None
    assert probe.classify("T1", True, exc) is None
    changed = SystemError("other")
    changed.__cause__ = exc.__cause__
    assert probe.classify("T3", True, changed) is None
    for cause in (TypeError(probe.CAUSE), DeprecationWarning("other")):
        exc.__cause__ = cause
        assert probe.classify("T3", True, exc) is None
