"""Small synthetic archive. Never consume a research case while testing packaging."""

import pytest

from radar_v2.files import Blocked
from scripts.replication import records


def test_record_roundtrip_and_changed_file(tmp_path, monkeypatch):
    source, public, target = [tmp_path / p for p in ("source", "public", "target")]
    sample = source / "main" / "data.json"
    sample.parent.mkdir(parents=True)
    sample.write_bytes(b"{}\n")
    monkeypatch.setattr(
        records,
        "audit_files",
        lambda work: {"matches": (work / "main" / "data.json").read_bytes() == b"{}\n"},
    )
    monkeypatch.setattr(
        records.tables, "build", lambda source: {"test.csv": b"tally\n1\n"}
    )
    assert records.pack(source, public) == {"matches": True}
    assert records.verify(public) == {"matches": True}
    index = records.restore(public, target)
    assert "main/data.json" in index["files"]
    assert (target / "main" / "data.json").read_bytes() == sample.read_bytes()
    with pytest.raises(Blocked):
        records.restore(public, target)
    with pytest.raises(Blocked):
        records.pack(source, public)
    summary = public / "test.csv"
    summary.write_bytes(b"tally\n0\n")
    with pytest.raises(Blocked, match="CSV summaries"):
        records.verify(public)
    summary.write_bytes(b"tally\n1\n")
    archive = public / records.ARCHIVE
    archive.write_bytes(archive.read_bytes() + b"x")
    with pytest.raises(Blocked, match="checksum"):
        records.verify(public)


def test_archive_rejects_unexpected_payloads():
    assert records.safe_name("main/replay-271828/adaptive.json.gz")
    for p in ("raw.log", "/a.json", "../b.json", "a/../data.json", "unrelated.whl"):
        assert not records.safe_name(p)
