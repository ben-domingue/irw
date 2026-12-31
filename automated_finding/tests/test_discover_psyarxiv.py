"""irw_discover_psyarxiv.py: ledger, secrecy and deposit-reading rules. Offline.

Run: python -m unittest automated_finding.tests.test_discover_psyarxiv -v
"""
import datetime as dt
import io
import json
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import irw_discover_psyarxiv as px  # noqa: E402

DAY = dt.date(2026, 12, 31)


def paper(i="abcde", links=(), **kw):
    return {"id": i, "title": "T | x", "abstract": "A", "tags": [], "publicationDoi": None,
            "firstPostedAt": "2026-12-30 10:00:00", "hasData": bool(links), "links": list(links), **kw}


def archive(members):
    b = io.BytesIO()
    with zipfile.ZipFile(b, "w") as z:
        for n, t in members.items():
            z.writestr(n, t)
    return b.getvalue()


class Dir(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.d = Path(tmp.name)
        for k, v in {"RUN": self.d / "run", "SEEN": self.d / "seen.csv",
                     "LEADS": self.d / "leads.csv", "PAGE": self.d / "page.md"}.items():
            p = mock.patch.object(px, k, v)
            p.start()
            self.addCleanup(p.stop)
        p = mock.patch.object(px.reserved, "text_is_reserved", lambda t: "secret" in t)
        p.start()
        self.addCleanup(p.stop)
        p = mock.patch.object(px.reserved, "drop_reserved", list)
        p.start()
        self.addCleanup(p.stop)
        px.RUN.mkdir()

    def run_files(self, papers, results):
        for name, rows in (("papers", papers), ("results", results)):
            (px.RUN / f"{name}.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows))


class Links(unittest.TestCase):
    def test_access_keys_are_removed(self):
        self.assertEqual(px.public_link("https://osf.io/8jd5c/?view_only=e8a17)"), "https://osf.io/8jd5c/")
        self.assertEqual(px.public_link("https://zenodo.org/records/1?preview=1&token=ey.J.x"),
                         "https://zenodo.org/records/1")

    def test_dataverse_id_survives(self):
        u = "https://dataverse.nl/dataset.xhtml?persistentId=doi:10.34894/ABC"
        self.assertEqual(px.public_link(u + "&version=1.0"), u)

    def test_doi_links_reach_their_repository_queue(self):
        for u, g in {"https://doi.org/10.5281/zenodo.1": "zenodo", "https://doi.org/10.17605/OSF.IO/HP7Y5": "osf",
                     "https://doi.org/10.17632/x.1": "mendeley", "https://doi.org/10.6084/m9.figshare.3": "figshare",
                     "https://researchbox.org/10515": "other"}.items():
            self.assertEqual(px.host_group(u), g)

    def test_error_text_never_carries_the_url(self):
        with mock.patch.object(px.bu, "_landing_url", side_effect=RuntimeError("404 for ...?view_only=KEY")):
            r = px.open_deposit("https://osf.io/abcde/?view_only=KEY", lambda d, u: False)
        self.assertEqual(r["flag"], "not_public")
        self.assertNotIn("KEY", json.dumps(r))


class Archives(unittest.TestCase):
    def test_only_real_tables_are_listed(self):
        z = archive({"r/data/s1.csv": "a", "__MACOSX/r/s1.csv": "a", "r/x.zip": "a", "r/code.R": "a"})
        self.assertEqual([m[0] for m in px.zip_tables(z)], ["r/data/s1.csv"])

    def test_licence_file(self):
        self.assertEqual(px.zip_licence(archive({"r/LICENSE": "Creative Commons Attribution 4.0"})), "cc-by")
        self.assertEqual(px.zip_licence(archive({"r/LICENSE.md": "Attribution-NonCommercial-NoDerivatives"})),
                         "cc-by-nc-nd")
        self.assertEqual(px.zip_licence(archive({"r/sub/LICENSE": "MIT License"})), "")

    def test_best_file_wins_and_identifiers_are_reported(self):
        rows = iter([{"flag": "pii_suspected", "data_file": "a.csv", "reasons": "x"},
                     {"flag": "good", "data_file": "b.csv", "reasons": "ok", "n_responses": 9}])
        with mock.patch.object(px, "triage_content", lambda c, n: next(rows)), \
                mock.patch.object(px.bu, "polite_get", lambda *a, **k: mock.Mock(content=b"")):
            r = px.triage_files([("u", "a.csv", 1), ("u", "b.csv", 1)])
        self.assertEqual((r["flag"], r["data_file"]), ("good", "b.csv"))
        self.assertIn("IDENTIFIERS (a.csv)", r["reasons"])

    def test_codebook_goes_last_and_the_rest_is_counted(self):
        kept, left = px.pick_files([("u", "codebook.csv", 99), ("u", "z.csv", 1), ("u", "data.csv", 1)], 2)
        self.assertEqual(([k[1] for k in kept], left), (["data.csv", "z.csv"], 1))


class Ledger(Dir):
    def test_retry_only_what_may_change_and_not_for_ever(self):
        row = {"flag": "not_public", "tries": "1", "last_tried": "2026-12-20"}
        self.assertTrue(px.due(row, DAY))
        self.assertFalse(px.due({**row, "last_tried": "2026-12-30"}, DAY))
        self.assertFalse(px.due({**row, "tries": "4"}, DAY))
        self.assertFalse(px.due({**row, "flag": "good"}, DAY))

    def fetch(self, listed):
        with mock.patch.object(px, "list_window", lambda a, b: listed), \
                mock.patch.object(px, "api_get", lambda u: {"dataLinks": ["https://osf.io/zzzzz"]}):
            px.fetch("a", "b", DAY)
        return [p["id"] for p in px.read_jsonl(px.RUN / "papers.jsonl")]

    def test_seen_papers_are_skipped_until_a_link_appears(self):
        px.write_csv(px.SEEN, px.SEEN_COLS, [
            {"id": i, "has_data": h, "flag": f, "last_tried": "2026-12-30", "tries": 1}
            for i, h, f in (("aaaaa", 1, "good"), ("bbbbb", 0, "no_data_link"), ("ccccc", 0, "no_data_link"))])
        got = self.fetch([paper("aaaaa", ["x"]), paper("bbbbb"), paper("ccccc", ["x"]), paper("ddddd")])
        self.assertEqual(sorted(got), ["ccccc", "ddddd"])

    def test_reserved_paper_leaves_no_trace(self):
        self.assertEqual(self.fetch([paper("aaaaa", abstract="secret")]), [])
        self.assertNotIn("aaaaa", "".join(p.read_text() for p in px.RUN.iterdir()))

    def test_reserved_deposit_leaves_no_trace(self):
        self.run_files([paper(links=["l"])], [{"id": "abcde", "n": 0, "flag": "reserved"}])
        px.record("2026-12-31")
        self.assertNotIn("abcde", px.SEEN.read_text() + px.LEADS.read_text())

    def test_record_twice_changes_nothing_and_keeps_bens_verdict(self):
        self.run_files([paper(links=["l"])], [{"id": "abcde", "n": 0, "flag": "good", "deposit": "D",
                                               "n_responses": 10, "reasons": "ok", "key_link": True}])
        px.record("2026-12-31")
        rows = px.read_csv(px.LEADS)
        self.assertTrue(rows[0]["reasons"].startswith("PRIVATE LINK"))
        rows[0]["ben_verdict"] = "skip"
        px.write_leads(rows)
        before = px.SEEN.read_text(), px.LEADS.read_text()
        px.record("2026-12-31")
        self.assertEqual(before, (px.SEEN.read_text(), px.LEADS.read_text()))
        self.assertNotIn("abcde", px.build())

    def test_likely_paper_without_a_file_becomes_a_lead(self):
        self.run_files([paper("aaaaa"), paper("bbbbb", ["l"])], [{"id": "bbbbb", "n": 0, "flag": "already_in_irw"}])
        v = self.d / "v.txt"
        v.write_text("aaaaa|likely|50-item test, data in supplement\nbbbbb|likely|same\n")
        px.verdicts(v)
        self.assertEqual([r["id"] for r in px.read_csv(px.LEADS)], ["aaaaa"])
        self.assertIn("T / x", px.build())

    def test_bad_verdict_lines_are_reported(self):
        self.run_files([paper("aaaaa")], [])
        v = self.d / "v.txt"
        v.write_text("aaaaa|maybe|x\nqqqqq|likely|x\n")
        with self.assertRaises(SystemExit) as e:
            px.verdicts(v)
        self.assertIn("qqqqq", str(e.exception))


class OsfRefusal(Dir):
    def test_refused_osf_deposit_waits_for_a_local_run(self):
        with mock.patch.object(px, "_osf_refuses", True), \
                mock.patch.object(px.bu, "_landing_url", lambda u: "https://osf.io/abcde/"), \
                mock.patch.object(px.reserved, "is_reserved", lambda *a: False):
            r = px.open_deposit("https://doi.org/10.17605/OSF.IO/ABCDE", lambda d, u: False)
        self.assertEqual(r["flag"], "needs_local")
        self.assertFalse(px.due({"flag": "needs_local", "tries": "1", "last_tried": "2026-12-01"}, DAY))

    def test_pending_fetches_only_those(self):
        px.write_csv(px.SEEN, px.SEEN_COLS, [{"id": i, "has_data": 1, "flag": f, "last_tried": "2026-12-30", "tries": 1}
                                             for i, f in (("aaaaa", "good"), ("bbbbb", "needs_local"))])
        with mock.patch.object(px, "api_get", lambda u: {**paper("bbbbb"), "dataLinks": ["https://osf.io/z"]}):
            px.fetch("", "", DAY, pending=True)
        self.assertEqual([p["id"] for p in px.read_jsonl(px.RUN / "papers.jsonl")], ["bbbbb"])


class Pacing(unittest.TestCase):
    def test_429_is_waited_out(self):
        answers = [mock.Mock(status_code=429, headers={"Retry-After": "7"}), mock.Mock(status_code=200)]
        slept = []
        with mock.patch.object(px.time, "sleep", slept.append):
            r = px.Paced()._call(lambda u: answers.pop(0), "https://throttled.example/x")
        self.assertEqual(r.status_code, 200)
        self.assertGreater(slept[-1], 6)


class Listing(unittest.TestCase):
    def test_short_listing_is_an_error(self):
        with mock.patch.object(px, "api_get", lambda u, p: {"total": 300, "results": [paper("aaaaa")]}):
            with self.assertRaises(RuntimeError):
                px.list_window("a", "b")


if __name__ == "__main__":
    unittest.main()
