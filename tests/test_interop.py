"""Contract checks for the follow-up compiler setting study, using synthetic data."""

import copy
from datetime import datetime, timezone

import pytest

from radar_v2.files import Blocked
from scripts.replication import interop


def test_study_scope_and_order():
    plans = list(interop.plans(interop.registry.lock()))
    assert len(plans) == 4
    assert {p["compiler"] for p in plans} == {
        "typescript-5.7.2.tgz",
        "typescript-5.9.3.tgz",
    }
    for p in plans:
        assert p["libraries"] == ["zod-3.24.1.tgz", "zod-4.3.4.tgz"]
        assert len(set(p["order"])) == 30
        assert {k for i, k, j in p["order"]} == {0, 1, 2}
    assert plans[0]["order"] != plans[2]["order"]
    js = interop.checker()
    assert js.count("skipLibCheck: false") == 1
    assert "skipLibCheck: context" not in js
    assert "settings: program.getCompilerOptions()" in js


def test_wrong_settings_missing_error_control_and_short_runs_block():
    spec = next(interop.plans(interop.registry.lock()))
    rows = []
    for i, k, j in spec["order"]:
        mode = ({}, {"allowSyntheticDefaultImports": True}, {"esModuleInterop": True})[
            k
        ]
        x = dict(
            target=7,
            module=1,
            moduleResolution=2,
            types=[],
            skipLibCheck=False,
            strict=True,
            noEmit=True,
            **mode,
        )
        rows.append(
            [
                i,
                k,
                j,
                dict(
                    settings=x,
                    errors=0,
                    counts={},
                    declarations=1,
                    locations=[],
                    sentinel=2322,
                ),
                "a" * 64,
            ]
        )
    d = dict(
        **interop.details(spec),
        seconds=3.0,
        rows=rows,
        created_utc=datetime.now(timezone.utc).isoformat(),
    )
    assert interop.validate(spec, d) == d
    faulty = copy.deepcopy(d)
    faulty["rows"][0][3]["settings"]["skipLibCheck"] = True
    with pytest.raises(Blocked, match="unexpected compiler setting"):
        interop.validate(spec, faulty)
    faulty = copy.deepcopy(d)
    faulty["rows"][1][3]["sentinel"] = 0
    with pytest.raises(Blocked, match="control"):
        interop.validate(spec, faulty)
    with pytest.raises(Blocked, match="missing configuration trials"):
        interop.validate(spec, dict(d, rows=rows[:-1]))
