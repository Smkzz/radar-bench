"""Small executable controls for the study estimands, without measured outcomes."""

from copy import deepcopy
import hashlib
from itertools import product
import json
from math import comb
from pathlib import Path
import subprocess
import sys

import pytest

from radar_v2 import (
    SUITE,
    acquire,
    design,
    engine,
    files,
    fit,
    learned,
    probe,
    worker,
)
from scripts.replication import (
    alternatives,
    certify,
    design_bounds,
    interventions,
    model_grid,
    recovery,
)


@pytest.mark.parametrize("index", range(1, 5))
def test_deployments_execute_the_expected_relation(index, monkeypatch, tmp_path):
    """Use only a stub API. Execute the actual money and operating input checks."""
    key = f"P{index:02}"
    work = tmp_path / "work"
    work.mkdir()
    monkeypatch.chdir(work)
    monkeypatch.setattr(worker, "WORK", work)
    monkeypatch.setattr(worker, "CACHE", tmp_path)
    pins = {}
    for name in ("early", "later"):
        (tmp_path / name).write_bytes(name.encode())
        pins[name] = {
            "size": len(name),
            "sha256": hashlib.sha256(name.encode()).hexdigest(),
            "version": name,
        }
    config = dict(
        family=key,
        seed=271828,
        files=pins,
        versions=["early", "later"],
        support=[],
        component="dummy",
        ecosystem="python",
    )
    monkeypatch.setattr(worker, "install", lambda files, dest: dest.mkdir())

    def fake_child(cmd, timeout):
        site, raw = cmd[-2:]
        job = json.loads(raw)
        assert not {"truth", "workload", "answer", "relation", "cell"}.intersection(job)
        assert job["version"] == ("early" if Path(site).name == "old" else "later")
        assert timeout == 45
        with monkeypatch.context() as mx:
            mx.setattr(sys, "argv", ["probe.py", site, raw])
            mx.setattr(sys, "path", list(sys.path))
            mx.setattr(probe, "version", lambda _: job["version"])
            mx.setattr(
                probe,
                "compatible",
                lambda family, legacy: not (legacy and job["version"] == "later"),
            )
            return subprocess.CompletedProcess(cmd, probe.main(), b"", b"")

    monkeypatch.setattr(worker, "command", fake_child)
    samples = worker.acquire(config)
    assert len(samples) == 480
    for task, cell, i, outcome, draw, _ in samples:
        assert outcome == interventions.predicted_exit(key, task, cell, draw)
        assert draw == worker.draw(271828, key, task, cell, i)
    assert {s[3] for s in samples} == {0, 42, 43, 44, 45}


def test_the_reported_fixed_and_adaptive_bounds_are_exact():
    result = design_bounds.audit()
    bounds = result["fixed_query_capacity"]
    assert bounds["1"]["endpoints_required"] is None
    assert bounds["4"]["endpoints_required"]["subsets_checked"] == 15
    assert bounds["4"]["endpoints_required"]["upper_bound_out_of_ten"] == 7
    assert bounds["4"]["unrestricted"]["upper_bound_out_of_ten"] == 10
    assert bounds["5"]["endpoints_required"]["upper_bound_out_of_ten"] == 10
    assert set(bounds["4"]["unrestricted"]["example"]) == set(
        alternatives.PANELS["free_four"]
    )
    for name, total in (
        ("adaptive", 22),
        ("free_four", 30),
        ("endpoint_five", 14),
        ("full", 0),
    ):
        result_for_rule = result["sensitivity"][name]["all_stable_tables"]
        assert result_for_rule["unmodeled"] == 247
        assert result_for_rule["wrong_single"] == total
    errors = result["sensitivity"]
    assert errors["full"]["one_readout_error"]["labeled_intermittent"] == 360
    assert (
        errors["one_outlier"]["one_readout_error"]["underlying_relation_recovered"]
        == 360
    )
    optimal = certify.open_class()
    assert optimal["observed_total"] == optimal["optimum_total"] == 524
    assert sum(optimal["cost_distribution"].values()) == 256
    assert optimal["nearest_nonsingles"]["certificate"] == {"n": 0, "d": 16}
    assert optimal["nearest_nonsingles"]["adaptive"] == {"n": 7, "d": 16}


@pytest.mark.parametrize("p", [0.01, 0.05, 0.1, 0.5, 0.99])
def test_detection_against_exact_binomial_count_enumeration(p):
    # Enumerate minority counts across cells by convolution independently.
    cell = [
        sum(
            comb(5, i) * p**i * (1 - p) ** (5 - i)
            for i in range(6)
            if min(i, 5 - i) == j
        )
        for j in range(3)
    ]
    masses = [1.0]
    for _ in range(8):
        new = [0.0] * (len(masses) + 2)
        for i, j in product(range(len(masses)), range(3)):
            new[i + j] += masses[i] * cell[j]
        masses = new
    estimate = design_bounds.intermittent_sensitivity(p)
    assert estimate["strict_detection"] == pytest.approx(sum(masses[1:]))
    assert estimate["tolerant_detection"] == pytest.approx(sum(masses[2:]))


def test_recovery_and_invariant_attribution_can_disagree():
    # Test all binary incident tables against a direct brute-force search.
    for outcomes in product((0, 1), repeat=8):
        table = dict(zip(design.CELLS, outcomes, strict=True))
        result = recovery.classify(table, table)
        assert result["reproduced"]
        assert result["invariant"] == (
            "".join(map(str, outcomes)) in ("00001111", "00110011")
        )
        assert len(result["queried"]) == (4 if outcomes[-1] else 1)
        min_cost = min(
            (3 - i.bit_count() for i, v in enumerate(outcomes) if not v), default=None
        )
        assert result["minimum_reversions"] == min_cost
        assert len(result["confirmed"]) == sum(
            outcomes[i] == 0 and outcomes[-1] == 1 for i in (3, 5, 6)
        )
    joint = {c: bits[0] for c, bits in design_bounds.IDEAL["joint"].items()}
    assert recovery.classify(joint, joint)["confirmed"] == ["client", "dependency"]
    assert not recovery.classify(joint, joint)["invariant"]
    changed = {**joint, "111": 0}
    assert not recovery.classify(joint, changed)["reproduced"]


def test_grid_has_no_implicit_preference_for_a_component():
    vectors, expected = model_grid.vectors()
    assert len(vectors) == 328 and len(expected) == 72
    for i, vector in enumerate(vectors[:256]):
        bits = format(i, "08b")
        assert vector == [int(k) * 5 for k in bits]
        assert model_grid.reverse(model_grid.reverse(bits)) == bits
        assert model_grid.classify(model_grid.reverse(bits)) == design.decoded(
            model_grid.classify(bits), True
        )
    tied = [([1] * 7 + [0], 1), ([0] + [1] * 7, 0)]
    assert fit.nearest([0] * 8, [tied]) == "unknown"
    assert fit.nearest([0] * 8, [tied[::-1]]) == "unknown"
    assert fit.nearest([0] * 8, [[([0] * 8, 0), ([5] * 8, 1)]]) == "x"
    assert model_grid.program("pretrained") == Path(fit.__file__).read_text()
    assert "torch.random.fork_rng" in model_grid.program("reinitialized")
    with pytest.raises(files.Blocked):
        model_grid.program("unrecorded")


def fake_count_run():
    # This fixture is solely for local validation of identity and denominators.
    # No training receipt produced by the experiment ever enters this test.
    inventory = files.lock()
    image = inventory["runner_image"]
    by_family = {
        k: {
            w: {
                s: [int(bit)] * 5
                for s, bit in zip(design.CELLS, bits or "00000000", strict=True)
            }
            for w, (_, bits) in design.GOLD.items()
        }
        for k in ("P01", "A02")
    }
    panels = {s: by_family for s in acquire.SEEDS}
    rows, features = learned.vectors(panels)
    runs = []
    for seed in fit.SEEDS:
        batches = list(fit.samples(seed))
        runs.append(
            dict(
                seed=seed,
                training_digest=files.digest(batches),
                examples=960,
                losses=[0.5] * 80,
                initial_sha256="a" * 64,
                trained_sha256="c" * 64,
                trained_parameters=17,
                untrained=["unknown"] * len(rows),
                trained=["x"] * len(rows),
                nearest=[fit.nearest(row, batches) for row in features],
            )
        )
    report = dict(
        suite=SUITE,
        mode="blinded-counts",
        model_inputs=files.sha(learned.MODEL),
        code=files.sha(Path(fit.__file__)),
        features=files.digest(features),
        mapping=files.digest(rows),
        status="COMPLETED",
        network="none",
        cleanup="verified",
        limits=engine.limits(4608, 2, 1200),
        image=image,
        image_id=engine.IMAGE_IDS[image],
        seeds=runs,
    )
    return report, panels, inventory["families"]


def test_learning_alignment_and_missing_denominators():
    report, panels, inventory = fake_count_run()
    result = learned.analyze_model(report, panels, inventory)
    for seed in fit.SEEDS:
        for acquisition in acquire.SEEDS:
            fake = result[str(seed)]["trained"][str(acquisition)]["compatibility"]
            assert fake["single"]["n"] == 4 and fake["single"]["wrong_slot"] == 2
            assert fake["conditional"]["false_single"] == 4
            assert fake["stress"]["false_single"] == 4
            assert fake["familiar_negatives"]["false_single"] == 12
    for key in ("mapping", "features", "code", "model_inputs"):
        with pytest.raises(files.Blocked):
            learned.analyze_model({**report, key: "wrong"}, panels, inventory)
    for key, value in [
        ("losses", [float("nan")] * 80),
        ("training_digest", "wrong"),
        ("trained_sha256", "a" * 64),
        ("nearest", []),
        ("trained", ["x"]),
    ]:
        altered = deepcopy(report)
        altered["seeds"][0][key] = value
        with pytest.raises(files.Blocked):
            learned.analyze_model(altered, panels, inventory)


def test_minimum_query_cost_depends_on_the_decision_problem():
    from scripts.replication import efficiency

    result = efficiency.audit()
    assert result["closed_stable"]["distribution"] == {"3": 7, "4": 2}
    assert result["closed_with_endpoints"]["total"] == 38
    assert result["ideal_adaptive_including_mixed"]["total"] == 40
    assert result["open_three_way"]["total"] == 524
    assert result["open_stable"]["total"] == 862
    assert result["open_stable"]["distribution"]["8"] >= 9


def test_exact_vector_overlap_counts_displays_and_missing_positives():
    from scripts.replication.overlap import partition

    rows = [(0, "A", w, b) for w, b in (("w00", False), ("w01", True), ("w08", True))]
    single = (0,) * 4 + (5,) * 4
    noise = (2,) * 8
    features = [single, single, noise]
    methods = {"example": ["x", "x", "y"]}
    out = partition(rows, features, methods, {single: "x"})
    assert out["in_fit"]["correct"] == {"example": 2}
    assert out["in_fit"]["correct_distinct"] == {"example": 1}
    assert out["unseen"]["single_displays"] == 0
    assert out["unseen"]["correct"] == {"example": 0}
    out = partition(rows, features, methods, {})
    assert out["unseen"]["single_displays"] == 2
    with pytest.raises(files.Blocked, match="target changed"):
        partition(rows, features, methods, {single: "y"})
    with pytest.raises(files.Blocked, match="inconsistent count mapping"):
        partition(rows, features, {"example": ["x", "unknown", "y"]}, {})
