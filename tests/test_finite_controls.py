"""Finite tests of the prespecified and exploratory comparators."""

from __future__ import annotations

import ast
import itertools

import pytest

from radar_v2 import design, fit, policy
from radar_v2.files import Blocked
from scripts.replication import certify, design_bounds, model_grid


def test_restricted_and_unrestricted_information_bounds():
    bound = design_bounds.best
    assert bound(1, True) is None
    assert bound(3, False)["upper_bound_out_of_ten"] < 10
    assert bound(4, False)["upper_bound_out_of_ten"] == 10
    assert bound(4, True)["upper_bound_out_of_ten"] == 7
    assert bound(4, True)["subsets_checked"] == 15
    assert bound(5, True)["upper_bound_out_of_ten"] == 10
    assert set(policy.FOUR) == set(bound(4, True)["example"])


def test_open_class_optimum_and_close_competitors():
    audit = certify.open_class()
    assert audit["observed_total"] == audit["optimum_total"] == 524
    assert sum(audit["cost_distribution"].values()) == 256
    assert audit["nearest_nonsingles"]["certificate"] == {"n": 0, "d": 16}
    assert audit["nearest_nonsingles"]["adaptive"] == {"n": 7, "d": 16}
    assert design_bounds.all_binary_relations("adaptive")["wrong_single"] == 22


@pytest.mark.parametrize("p", [0, 0.01, 0.25, 0.5, 0.75, 1])
def test_detection_with_one_or_two_minority_observations(p):
    # Independent convolution of the exact five-trial distribution in each cell.
    dist = [1.0, 0.0, 0.0]
    for _ in range(8):
        new = [0.0, 0.0, 0.0]
        for row in itertools.product((0, 1), repeat=5):
            n = sum(row)
            for i, probability in enumerate(dist):
                new[min(2, i + min(n, 5 - n))] += (
                    probability * p**n * (1 - p) ** (5 - n)
                )
        dist = new
    rates = design_bounds.intermittent_sensitivity(p)
    assert rates["strict_detection"] == pytest.approx(dist[1] + dist[2], abs=2e-13)
    assert rates["tolerant_detection"] == pytest.approx(dist[2], abs=2e-13)


def test_flip_costs_and_count_grid_agree():
    features, intended = model_grid.vectors()
    assert len(features) == len(set(map(tuple, features))) == 328
    expected = [
        s for name, (_, s) in design.GOLD.items() if name not in ("w08", "w10", "w11")
    ]
    corrupt = set(map(tuple, features[256:]))
    for bits in expected:
        where = [
            row
            for row in corrupt
            if sum(abs(5 * int(a) - b) for a, b in zip(bits, row, strict=True)) == 1
        ]
        assert len(where) == 8
    assert len(intended) == 72
    for s in expected:
        assert model_grid.reverse(model_grid.reverse(s)) == s
    for method, wanted in (("full", 0), ("one_outlier", 360)):
        assert (
            design_bounds.single_flip(method)["underlying_relation_recovered"] == wanted
        )


def test_ablation_is_paired_and_no_evaluation_labels_are_injected():
    import inspect

    original = model_grid.program("pretrained")
    assert original == inspect.getsource(fit)
    other = model_grid.program("reinitialized")
    assert "torch.random.fork_rng" in other
    for variant in (original, other):
        ast.parse(variant)
        assert inspect.getsource(fit.samples) in variant
        assert variant.index("trained.append(") < variant.index(
            "data = json.load(sys.stdin)"
        )
    with pytest.raises(Blocked):
        model_grid.program("unknown")


def test_effective_reversions_are_distinct_from_single_claims():
    from scripts.replication import recovery

    joint = {s: int(s[0] == s[1] == "1") for s in design.CELLS}
    r = recovery.classify(joint, joint)
    assert r["confirmed"] == ["client", "dependency"] and not r["invariant"]
    for bits in itertools.product((0, 1), repeat=8):
        tab = dict(zip(design.CELLS, bits, strict=True))
        answer = recovery.classify(tab, tab)
        assert answer["reproduced"]
        assert len(answer["queried"]) == (4 if bits[-1] else 1)
        if answer["invariant"]:
            assert len(answer["confirmed"]) == 1
        if bits[-1]:
            for neighbor in ("011", "101", "110"):
                counter = {**tab, neighbor: 1 - tab[neighbor]}
                assert not recovery.classify(tab, counter)["reproduced"]
