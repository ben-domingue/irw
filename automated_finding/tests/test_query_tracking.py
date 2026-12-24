"""The search term that found a candidate is recorded with its verdict (irw#4100)."""
import csv
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import irw_batch_updated as b  # noqa: E402
import irw_discover_monthly as m  # noqa: E402
import irw_discover_updated as d  # noqa: E402

COLS = ["source", "title", "doi", "published", "url", "query"]


def _read(path):
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def _write(path, rows, cols=COLS):
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=cols, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)


def cand(n, query=""):
    return {"source": "zenodo", "title": f"t{n}", "doi": f"10.5281/zenodo.{n}",
            "published": "", "url": "", "query": query}


def from_fake(query):
    """Every term returns deposit 1; each also returns one of its own."""
    own = {"grit": 2, "hope": 3}[query]
    for n in (1, own):
        yield d.Hit("fake", f"questionnaire {n}", "", f"10.5281/zenodo.{n}")


class QueryTrackingTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.addCleanup(os.chdir, os.getcwd())     # runs before the cleanup above
        os.chdir(tmp.name)
        self.calls, self.flags = [], {}

        def fake(row):
            self.calls.append(row["doi"])
            return {"source": row["source"], "title": row["title"], "url": "",
                    "doi": row["doi"], "license": "", "reasons": "", "density": "",
                    "flag": self.flags.get(row["doi"], "good")}
        p = mock.patch.object(b, "process_one", fake)
        p.start()
        self.addCleanup(p.stop)

    def test_join_queries_is_an_ordered_union(self):
        self.assertEqual(d.join_queries("grit", "hope | grit", "", None), "grit | hope")

    def test_discover_names_every_term(self):
        hits = d.discover(["grit", "hope"], set(), False, sources=[from_fake])
        self.assertEqual([(h.doi[-1], h.query) for h in hits], [
            ("1", "grit | hope"), ("2", "grit"), ("3", "hope")])

    def test_manual_discovery_csv_names_every_term(self):
        out = Path("c.csv")
        with mock.patch.object(d, "SOURCES", [from_fake]), \
             mock.patch.object(d, "_load_auto_exclusions", set), \
             mock.patch.object(d, "preflight_deps", lambda: None), \
             mock.patch.object(d, "in_runs_dir", lambda p: p), \
             mock.patch.object(sys, "argv", ["x", "grit", "hope", "--all", "--out", str(out)]):
            d.main()
        self.assertEqual([r["query"] for r in _read(out)], ["grit | hope", "grit", "hope"])

    def test_monthly_discovery_csv_has_a_row_per_term(self):
        out = Path("c.csv")
        with mock.patch.dict(m.SOURCE_MAP, {"fake": from_fake}), \
             mock.patch.object(m, "_load_auto_exclusions", set), \
             mock.patch.object(m, "preflight_deps", lambda: None), \
             mock.patch.object(m, "resolve_out_path", lambda *a: str(out)), \
             mock.patch.object(m, "append_log_rows", lambda rows: None), \
             mock.patch.object(sys, "argv",
                               ["x", "--sources", "fake", "--terms", "grit", "hope"]):
            m.main()
        self.assertEqual([(r["doi"][-1], r["query"]) for r in _read(out)], [
            ("1", "grit"), ("2", "grit"), ("1", "hope"), ("3", "hope")])

    def test_repeats_are_triaged_once_and_credited_to_both_terms(self):
        _write("c.csv", [cand(1, "grit"), cand(2, "grit"), cand(1, "hope")])
        b.run_batch("c.csv", "out.csv", None, resume=False, checkpoint="ck")
        self.assertEqual(self.calls, ["10.5281/zenodo.1", "10.5281/zenodo.2"])
        want = {"10.5281/zenodo.1": "grit | hope", "10.5281/zenodo.2": "grit"}
        self.assertEqual({r["doi"]: r["query"] for r in _read("out.csv")}, want)
        self.assertEqual({r["key"]: r["query"] for r in _read(b.KEY_QUERIES_PATH)}, want)

    def test_backlog_carries_the_query_to_the_run_that_triages_it(self):
        self.flags["10.5281/zenodo.1"] = "download_failed"
        _write("c.csv", [cand(1, "grit"), cand(2, "grit"), cand(3, "hope")])
        b.run_batch("c.csv", "out.csv", 2, resume=False, checkpoint="ck", backlog="bl.csv")
        self.assertEqual({r["doi"][-1]: r["query"] for r in _read("bl.csv")}, {"1": "grit", "3": "hope"})
        self.flags.clear()
        _write("c.csv", [cand(3, "optimism")])
        b.run_batch("c.csv", "out.csv", None, resume=False, checkpoint="ck", backlog="bl.csv")
        self.assertEqual({r["key"][-1]: r["query"] for r in _read(b.KEY_QUERIES_PATH)}, {
            "2": "grit", "1": "grit", "3": "hope | optimism"})

    def test_resume_fills_a_checkpoint_that_predates_the_column(self):
        b.append_checkpoint("ck", "10.5281/zenodo.1", {"doi": "10.5281/zenodo.1", "flag": "good",
                                                       "density": ""})
        _write("c.csv", [cand(1, "grit")])
        b.run_batch("c.csv", "out.csv", None, resume=True, checkpoint="ck")
        self.assertEqual(_read("out.csv")[0]["query"], "grit")
        self.assertEqual(_read(b.KEY_QUERIES_PATH)[0]["query"], "grit")

    def test_candidates_without_a_query_column_still_run(self):
        _write("c.csv", [cand(1)], cols=COLS[:-1])
        b.run_batch("c.csv", "out.csv", None, resume=False, checkpoint="ck")
        self.assertNotIn("query", _read("out.csv")[0])
        self.assertEqual(list(_read(b.SEEN_KEYS_PATH)[0]), ["key", "date", "flag", "refined_flag"])
        self.assertFalse(Path(b.KEY_QUERIES_PATH).exists())

    def test_ignore_seen_keys_records_nothing(self):
        _write("c.csv", [cand(1, "grit")])
        b.run_batch("c.csv", "out.csv", None, resume=False, checkpoint="ck", ignore_seen_keys=True)
        self.assertFalse(Path(b.KEY_QUERIES_PATH).exists())


if __name__ == "__main__":
    unittest.main()
