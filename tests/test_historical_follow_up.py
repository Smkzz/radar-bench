"""Contract checks use synthetic outcomes. No release observations included."""

from __future__ import annotations

from copy import deepcopy
from pathlib import Path

import pytest

from radar_v2.files import Blocked, read
from scripts.replication import follow_up as f


def fake(key, seed):
    plan = f.plan(key, seed)
    doc = f.provenance(plan)
    answer = (
        dict(
            first_preserved=True,
            literal_none=True,
            missing=True,
            dtype="object",
            second_type="NoneType",
        )
        if key == "A03"
        else {}
    )
    doc.update(
        created_utc="2026-12-29T00:00:00+00:00",
        seconds=12.4,
        fixture_sha256="b" * 64 if key == "A01" else None,
        rows=[
            [i, j, 0, dict(answer), "a" * 64]
            for i, j in f.schedule(seed, key, len(plan["wheels"]))
        ],
    )
    return plan, doc


def test_selection_and_installation_contract():
    pins = read(f.PINS)
    assert len(pins["additional_files"]) == 6
    assert len(pins["withdrawn"]) == 1
    assert next(iter(pins["withdrawn"])).startswith("pandas-3.0.4-")
    assert set(pins["families"]) == set(f.CASES)
    assert sum(map(len, pins["families"].values())) == 16
    for key in f.CASES:
        for seed in f.SEEDS:
            cfg, doc = fake(key, seed)
            assert f.validate(cfg, doc) == doc
            assert Path(next(iter(cfg["files"]))).suffix == ".whl"
            assert {tuple(row[:2]) for row in doc["rows"]} == {
                (i, j) for i in range(len(cfg["wheels"])) for j in range(5)
            }


@pytest.mark.parametrize(
    "error",
    ["repeat", "missing", "incorrect", "abnormal", "metadata", "fixture", "version"],
)
def test_failed_follow_up_is_preserved_as_inconclusive(error):
    cfg, doc = fake("A01", f.SEEDS[0])
    rows = doc["rows"]
    if error == "repeat":
        rows[1] = rows[0]
    elif error == "missing":
        rows.pop()
    elif error == "incorrect":
        rows[0][2] = False
    elif error == "abnormal":
        rows[0][2] = -11
    elif error == "metadata":
        doc["image_id"] = "x"
    elif error == "fixture":
        doc["fixture_sha256"] = None
    elif error == "version":
        cfg["wheels"].reverse()
    with pytest.raises(Blocked):
        f.validate(cfg, doc)


def test_dictionary_type_can_change_without_losing_missingness():
    cfg, doc = fake("A03", f.SEEDS[0])
    pristine = deepcopy(doc)
    row = doc["rows"][0]
    row[3].update(literal_none=False, dtype="Int64", second_type="NAType")
    with pytest.raises(Blocked):
        f.validate(cfg, doc)
    row[2] = 42
    f.validate(cfg, doc)
    summary = f.summarize("A03", [doc, pristine])[row[0]]
    assert not summary["stable"]
    assert summary["failures_out_of_five"] == [1, 0]
    assert all(v["missing"] for v in summary["details"])


def test_unexpected_release_exit_blocks_reporting():
    cfg, doc = fake("A05", f.SEEDS[1])
    doc["rows"][0][2] = -11
    f.validate(cfg, doc)
    doc["rows"][0][2] = 42
    with pytest.raises(Blocked):
        f.validate(cfg, doc)


def test_maintenance_sequence_keeps_every_version_and_binds_prior_bytes(tmp_path):
    from radar_v2 import files
    from scripts.replication import patches, tables, windows

    prior, extension = tmp_path / "prior", tmp_path / "maintenance"
    for key in f.CASES:
        for seed in f.SEEDS:
            _, record = fake(key, seed)
            files.write(prior / f"{key}-{seed}.json", record)
            if key not in patches.SERIES:
                continue
            spec = patches.plan(key, seed)
            record.update(f.provenance(spec))
            record["rows"] = [
                [
                    i,
                    j,
                    0 if i != 2 else 42,
                    (
                        dict(
                            first_preserved=True,
                            literal_none=i != 2,
                            missing=True,
                            dtype="Int64" if i == 2 else "object",
                            second_type="NAType" if i == 2 else "NoneType",
                        )
                        if key == "A03"
                        else {}
                    ),
                    "a" * 64,
                ]
                for i, j in f.schedule(seed, key, 4)
            ]
            files.write(extension / f"{key}-{seed}.json", record)
    files.write(prior / "summary.json", f.recount(prior))
    files.write(extension / "summary.json", patches.recount(prior, extension))
    result = patches.verify(prior, extension)
    assert windows.historical(prior) == 160
    assert windows.historical(extension, extended=True) == 80
    assert len(tables.historical(extension, extended=True).splitlines()) == 9
    assert result["A01"]["passing"] == ["2.1.0", "2.1.1", "2.1.2", "2.1.4"]
    # A pass, reappearance and later pass remain individually visible.
    assert result["A03"]["passing"] == ["1.4.0", "1.4.1", "1.4.2", "1.4.4"]
    receipt = extension / f"A01-{f.SEEDS[0]}.json"
    doc = files.read(receipt)
    doc["fixture_sha256"] = "d" * 64
    receipt.write_bytes(files.canonical(doc))
    with pytest.raises(Blocked, match="different fixture"):
        patches.verify(prior, extension)
