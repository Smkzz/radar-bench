"""Use independent marked observations to catch reliance on a historical default."""

import json
from pathlib import Path
import shutil
import subprocess

import pytest

from radar_v2 import SUITE, analysis, design, worker
from radar_v2.files import HERE, read
from scripts.replication import heading


WITNESS = HERE.parent / "evidence/interventions-v2.0/setup/marked.json"
NODE = shutil.which("node")


def test_a_shared_default_still_blocks_even_if_accuracy_is_high():
    assert SUITE == "interventions-v2.1"
    rows = heading.verify(read(WITNESS))
    assert len({r["html"] for r in rows if r["mode"] == "default"}) == 1
    assert len({r["html"] for r in rows if r["mode"] == "enabled"}) == 2
    measured = {}
    for w, (_, signature) in design.GOLD.items():
        by_cell = {}
        for cell, bit in zip(design.CELLS, signature or "00000000", strict=True):
            c, d, e = map(int, cell)
            legacy = worker.deployment(w, c, e)["call"] == "legacy"
            value = int((legacy and d == 0) or bit == "1")
            by_cell[cell] = [value] * 5 if signature else [0, 0, 0, 0, 1]
        measured[w] = by_cell
    differences = design.concordance({"J03": measured})
    assert len(differences) == 14
    assert {v[1] for v in differences} == {"w01", "w02", "w03", "w06", "w10", "w11"}
    assert (
        analysis.result_status(
            [dict(fixture_integrity=not differences, metadata=True, accuracy=True)]
        )
        == "BLOCKED_INTERPRETATION"
    )


@pytest.mark.skipif(NODE is None, reason="optional local Node runtime")
@pytest.mark.parametrize("release", ["7.0.5", "8.0.1"])
@pytest.mark.parametrize("call", ["legacy", "portable"])
def test_real_probe_against_explicit_and_implicit_options(
    tmp_path: Path, release, call
):
    # This stub only returns the captured HTML for the exact call it receives.
    # The four calls exercise the real consumer, not a second decision rule.
    examples = {
        r["mode"]: r["html"]
        for r in heading.verify(read(WITNESS))
        if r["version"] == release
    }
    package = tmp_path / "marked"
    package.mkdir()
    (package / "package.json").write_text(
        json.dumps(dict(name="marked", version=release))
    )
    (package / "index.js").write_text(
        "const records=" + json.dumps(examples) + ";\n"
        "exports.parse=(s,o)=>{if(s!=='# North')throw Error('wrong text');"
        "return records[o===undefined?'default':o.headerIds===true?'enabled':'disabled'];};"
    )
    (tmp_path / "profile.json").write_text("{}")
    job = dict(
        worker.deployment("w01", 0, 0), family="J03", package="marked", version=release
    )
    job.update(call=call, configuration=str(tmp_path))
    result = subprocess.run(
        [NODE, HERE / "probe.js", package, json.dumps(job)],
        capture_output=True,
        timeout=30,
    )
    assert result.returncode == (42 if call == "legacy" and release == "8.0.1" else 0)
