"""Calendar tests use manufactured two-acquisition data, never measured outcomes."""

from copy import deepcopy
from itertools import product

import pytest

from radar_calendar import acquire, analysis, registry
from radar_v2 import files
from scripts.replication import windows, tables


def example():
    return dict(errors=0, counts={}, locations=[], declarations=1, sentinel=2322)


def test_select_stable_by_version_not_last_uploaded():
    timeline = {
        k: v + "T12:56:04Z"
        for k, v in [
            ("1.10.0", "2021-12-31"),
            ("1.9.9", "2022-10-25"),
            ("1.12.0", "2023-01-01"),
            ("2.0.0-rc.3", "2024-01-02"),
            ("5.0.0", "2026-01-01"),
        ]
    }
    assert registry.select(timeline) == ["1.10.0", "1.12.0", "1.12.0", "1.12.0"]


def test_inventory_counts_physical_versions():
    data = registry.lock()
    plans = list(acquire.plans(data))
    assert len(set(map(acquire.record_name, plans))) == len(plans) == 32
    assert len(data["artifacts"]) == 18
    assert sum(len(acquire.schedule(p)) for p in plans) == 1120
    assert len(acquire.ordered_unique(data, "superstruct")) == 2
    for p in plans:
        assert set(acquire.schedule(p)) == set(
            product(range(len(p["libraries"])), range(2), range(5))
        )


@pytest.mark.parametrize(
    "change",
    [
        dict(sentinel=0),
        dict(declarations=0),
        dict(errors=False),
        dict(
            counts={"library/2307": 1},
            errors=1,
            locations=[["library/2307", "f", 1, 1]],
        ),
        dict(
            counts={"library/1024": 2},
            errors=2,
            locations=[["library/1024", "f", 1, 1]],
        ),
        dict(
            counts={"library/1024": 1},
            errors=1,
            locations=[["consumer/1024", "f", 1, 1]],
        ),
    ],
)
def test_preflight_control_is_mandatory(change):
    with pytest.raises(files.Blocked):
        acquire.validate_outcome({**example(), **change})


def synthetic(spec):
    return dict(
        **acquire.provenance(spec),
        seconds=3.0,
        created_utc="2026-12-29T12:35:00+00:00",
        rows=[[*r, example(), "a" * 64] for r in acquire.schedule(spec)],
    )


def test_diagnostic_stability_and_slot_counterfactuals(tmp_path):
    data = registry.lock()
    for spec in acquire.plans(data):
        record = synthetic(spec)
        # Manufacture a test where all compilers since 2023 fail.
        if spec["compiler"] != acquire.ordered_unique(data, "typescript")[0]:
            for row in record["rows"]:
                row[3].update(
                    errors=1,
                    counts={"consumer/2322": 1},
                    locations=[["consumer/2322", "0/example.ts", 3, 1]],
                )
        files.write(tmp_path / (acquire.record_name(spec) + ".json"), record)
    result = analysis.results(tmp_path)
    assert result["adjacent"]["targets"] == {"x": 4, "unknown": 8}
    assert result["adjacent"]["unchanged"] == 2
    assert (
        result["adjacent"]["methods"]["certificate"]["canonical"]["accuracy"]["n"] == 12
    )
    assert result["adjacent"]["methods"]["full"]["swapped"]["single_recall"]["n"] == 4
    assert result["adjacent"]["methods"]["full"]["inconsistent_claim"] == 0
    assert not result["instability"]
    assert result["longer"]["targets"] == {"x": 8, "unknown": 4}
    analysis.report(tmp_path)
    assert analysis.report(tmp_path, verify=True) == "FINITE_CALENDAR_ONLY"
    assert windows.typechecks(tmp_path)["aggregate_rates"] == 560
    parts = {k: result[k] for k in ("adjacent", "longer")}
    assert len(tables.panel(parts, True).splitlines()) == 25
    assert len(tables.decisions(parts).splitlines()) == 57
    cfg = next(acquire.plans(data))
    first = tmp_path / (acquire.record_name(cfg) + ".json")
    doc = deepcopy(files.read(first))
    doc["rows"][0][3]["declarations"] = 2
    first.write_bytes(files.canonical(doc))
    result = analysis.results(tmp_path)
    assert not result["instability"] and len(result["diagnostic_variation"]) == 1
    doc["rows"][0][3].update(
        errors=1,
        counts={"consumer/2322": 1},
        locations=[["consumer/2322", "0/example.ts", 3, 1]],
    )
    first.write_bytes(files.canonical(doc))
    assert analysis.results(tmp_path)["status"] == "BLOCKED_INTERPRETATION"
    with pytest.raises(files.Blocked):
        analysis.report(tmp_path, verify=True)
    doc["rows"].pop()
    first.write_bytes(files.canonical(doc))
    with pytest.raises(files.Blocked):
        analysis.results(tmp_path)
