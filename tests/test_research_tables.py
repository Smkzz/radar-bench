"""Printed counts must equal the recorded values, including undefined rates."""

import pytest
from scripts import check_research_tables as publication


def test_reconcile_cells_and_missing_denominators():
    row = ["Contingent", "2/7", "—"]
    record = {"a_n": "2", "a_d": "7", "b_n": "0", "b_d": "0"}
    values = [publication.rate(record, k) for k in ("a", "b")]
    assert publication.check(row, values) == 2
    with pytest.raises(ValueError, match="Contingent"):
        publication.check(row, ["2/7", "0/0"])
    with pytest.raises(ValueError, match="Contingent"):
        publication.check(row, ["2/7"])


def test_table_shape(tmp_path, monkeypatch):
    monkeypatch.setattr(publication, "DOCS", tmp_path)
    (tmp_path / "RESULT.md").write_text(
        "| Kind | Count |\n|---|---:|\n| Method¹ | 32 |\n\nBody\n", encoding="utf-8"
    )
    assert publication.table("RESULT", "Kind", 1) == [["Method", "32"]]
    with pytest.raises(ValueError, match="expected 2 rows"):
        publication.table("RESULT", "Kind", 2)
