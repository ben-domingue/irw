import datetime as dt
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import build_list as B
import fetch_articles as A
import record_screened as R


def art(doi, title="A study"): return dict(doi=doi, title=title)


def test_window_is_inclusive_of_the_lookback():
    assert A.window(dt.date(2027, 1, 15), 45) == ("2026-12-01", "2027-01-15")


def test_dedupe_against_seen_and_within_batch():
    got = A.keep_new([art("10.1/a"), art("10.1/b"), art("10.1/b"), art("10.1/c", "Correction to Smith (2020)"), art("10.1/d", "")], {"10.1/a"})
    assert [a["doi"] for a in got] == ["10.1/b"]


def test_doi_normalised():
    assert A.norm_doi("https://doi.org/10.1037/MET0001") == A.norm_doi("doi:10.1037/met0001") == "10.1037/met0001"


def test_clean_strips_markup():
    assert A.clean("<jats:p>Fit &amp;lt; .05</jats:p>") == "Fit < .05"


def test_parts_hold_every_abstract(tmp_path):
    items = [dict(id=i, title="t", journal="j", abstract="x" * 900) for i in range(50)]
    n = A.write_parts(items, tmp_path, size=5000)
    text = "".join(f.read_text() for f in tmp_path.glob("part*.txt"))
    assert n > 1 and all(f"[{i}] " in text for i in range(50))


def test_every_article_needs_one_verdict():
    arts = [dict(id=1, doi="a"), dict(id=2, doi="b")]
    assert [r["verdict"] for r in R.merge(arts, ["1|keep|x", "2|drop|y"], "d")] == ["keep", "drop"]
    for bad in (["1|keep|x"], ["1|keep|x", "2|maybe|y"], ["1|keep|x", "1|drop|x", "2|drop|y"], ["1|keep|", "2|drop|y"]):
        with pytest.raises(ValueError): R.merge(arts, bad, "d")


def idea(**k):
    return {**{c: "x" for c in B.IDEA}, "read": "full_text", "rank": "1", "n_tables": 5, "n_sources": 3, "largest_source_tables": 2,
            "ben_verdict": "", "ben_note": "", "run_date": "2027-01-01", **k}


def test_incomplete_ideas_are_refused():
    B.check([idea()])
    for bad in (dict(claim=""), dict(read="skimmed"), dict(ben_verdict="yes")):
        with pytest.raises(ValueError): B.check([idea(**bad)])


def test_list_orders_runs_and_moves_verdicts():
    md = B.render([idea(claim="Old", run_date="2027-01-01"), idea(claim="New", run_date="2027-01-15"), idea(claim="Bad", ben_verdict="no", ben_note="done before"),
                   idea(claim="Go", ben_verdict="pursue")], [])
    assert md.index("### Go") < md.index("### New") < md.index("### Old") < md.index("Marked no") < md.index("- Bad (done before)")


def test_combine_fills_gaps_and_keeps_one_entry_per_doi():
    x = dict(doi="a", abstract="", abstract_source="", pmcid="")
    got = A.combine([x], [dict(doi="a", abstract="t", abstract_source="europepmc", pmcid="PMC1"), dict(doi="b", abstract="", abstract_source="", pmcid="")])
    assert [g["doi"] for g in got] == ["a", "b"] and got[0]["abstract"] == "t" and got[0]["pmcid"] == "PMC1"


def test_blocked_crossref_is_reported_and_total_failure_stops(tmp_path, monkeypatch):
    import json
    def down(*a): raise OSError("403 Forbidden")
    row = dict(doi="10.1/new", title="T", journal="Assessment", tier="core", authors=[], created="", abstract="x", abstract_source="europepmc", pmcid="")
    monkeypatch.setattr(sys, "argv", ["f", "--out", str(tmp_path)])
    monkeypatch.setattr(A, "crossref_items", down)
    monkeypatch.setattr(A, "europepmc_items", lambda *a: [row])
    monkeypatch.setattr(A, "europepmc", lambda i: 0); monkeypatch.setattr(A, "pubmed", lambda i: 0)
    A.main()
    s = json.loads((tmp_path / "fetch_summary.json").read_text())
    assert "crossref" in s["sources_failed"] and s["with_abstract"] == 1
    monkeypatch.setattr(A, "europepmc_items", down)
    with pytest.raises(SystemExit): A.main()
