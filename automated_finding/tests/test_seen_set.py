"""seen_set.py: the seen-set built from the three tracked ledgers (irw#3742).

Offline. Fixture rows are written to a temp directory in the real ledgers' columns; the one
test that reads the committed files only checks that each ledger is read at all, because the
failure worth guarding against is a renamed column reading as an empty ledger.

Run: python -m unittest discover -s automated_finding/tests -t . -v
"""
import csv
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import seen_set  # noqa: E402

RANKINGS = ("source", "key", "title", "doi", "licence", "status", "table", "notes")
CONJOINT = ("doi", "title", "licence", "lead", "status", "tables", "notes")
BIBLIO = ("table", "DOI__for_paper_", "DOI__for_data_", "Reference_x", "URL__for_data_")


def _write(path, header, rows):
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=header, restval="", lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    return path


class Fixture(unittest.TestCase):
    """A rankings ledger, a conjoint ledger and a conj_biblio, each with a few rows."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        d = Path(tmp.name)
        self.paths = {
            "rankings": _write(d / "rankings.csv", RANKINGS, [
                {"source": "fairvote", "key": "rcv_a", "doi": "10.7910/DVN/AMK8PJ"},
                {"source": "nswec", "key": "nsw_a",
                 "doi": "https://pastvtr.elections.nsw.gov.au/SG1901/LA/gosford/preferences/"},
                {"source": "pool", "key": "pool_a", "doi": ""},
            ]),
            "conjoint": _write(d / "conjoint.csv", CONJOINT, [
                {"doi": "10.7910/dvn/thjyqr", "lead": "pilot", "status": "uploaded"},
                {"doi": "10.17605/OSF.IO/74Q69", "lead": "held", "status": "held"},
                {"doi": "NA"},
            ]),
            "biblio": _write(d / "conj_biblio.csv", BIBLIO, [
                {"table": "t1", "DOI__for_paper_": "10.1016/j.ocecoaman.2017.12.017",
                 "DOI__for_data_": "10.18710/OFG1XW",
                 "URL__for_data_": "https://doi.org/10.18710/OFG1XW"},
                # an OSF deposit that shows up only as a data URL
                {"table": "t2", "DOI__for_paper_": "NA", "DOI__for_data_": "",
                 "URL__for_data_": "https://osf.io/Ab3Cd/files/osfstorage?view_only=x"},
                {"table": "t3", "DOI__for_paper_": "", "DOI__for_data_": "NA", "URL__for_data_": ""},
            ]),
        }
        self.seen = seen_set.seen_set(**self.paths)


class SeenSetTest(Fixture):
    def test_conjoint_held_deposit_is_seen(self):
        # on the conjoint ledger only, by its OSF DOI, as a `held` row
        for spelling in ("10.17605/osf.io/74q69", "https://doi.org/10.17605/OSF.IO/74Q69",
                         "osf.io/74q69", "74Q69"):
            self.assertTrue(seen_set.is_seen(self.seen, spelling), spelling)

    def test_osf_deposit_that_is_only_a_data_url_is_seen_by_node_id(self):
        for spelling in ("ab3cd", "AB3CD", "osf.io/ab3cd", "https://osf.io/ab3cd/",
                         "10.17605/osf.io/ab3cd", "doi:10.17605/OSF.IO/AB3CD"):
            self.assertTrue(seen_set.is_seen(self.seen, spelling), spelling)
        self.assertFalse(seen_set.is_seen(self.seen, "ab3ce"))

    def test_every_ledger_and_column_contributes(self):
        self.assertTrue(seen_set.is_seen(self.seen, "10.7910/DVN/AMK8PJ"))                 # rankings
        self.assertTrue(seen_set.is_seen(self.seen, "https://pastvtr.elections.nsw.gov.au"
                                         "/sg1901/la/gosford/preferences"))                 # rankings URL
        self.assertTrue(seen_set.is_seen(self.seen, "10.7910/dvn/thjyqr"))                  # conjoint
        self.assertTrue(seen_set.is_seen(self.seen, "10.1016/j.ocecoaman.2017.12.017"))     # biblio paper
        self.assertTrue(seen_set.is_seen(self.seen, "10.18710/ofg1xw"))                     # biblio data
        self.assertFalse(seen_set.is_seen(self.seen, "10.1234/not.in.any.ledger"))

    def test_empty_and_na_cells_add_nothing(self):
        self.assertEqual(self.seen, {
            "10.7910/dvn/amk8pj",
            "url:pastvtr.elections.nsw.gov.au/sg1901/la/gosford/preferences",
            "10.7910/dvn/thjyqr", "osf:74q69",
            "10.1016/j.ocecoaman.2017.12.017", "10.18710/ofg1xw",
            "osf:ab3cd",
        })
        for empty in (None, "", "  ", "NA", "n/a", "nan"):
            self.assertIsNone(seen_set.normalise(empty), repr(empty))
            self.assertFalse(seen_set.is_seen(self.seen, empty), repr(empty))

    def test_a_missing_column_raises_instead_of_reading_nothing(self):
        d = Path(self.paths["biblio"]).parent
        bad = _write(d / "renamed.csv", ("table", "DOI (for paper)", "DOI__for_data_", "URL__for_data_"), [])
        with self.assertRaises(ValueError) as cm:
            seen_set.seen_set(**{**self.paths, "biblio": bad})
        self.assertIn("DOI__for_paper_", str(cm.exception))

    def test_root_lays_out_the_ledgers(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        for name, (rel, _) in seen_set.LEDGERS.items():
            (root / rel).parent.mkdir(parents=True, exist_ok=True)
            (root / rel).write_bytes(Path(self.paths[name]).read_bytes())
        self.assertEqual(seen_set.seen_set(root), self.seen)
        # an explicit path wins over the root
        other = _write(root / "other.csv", CONJOINT, [{"doi": "10.1/x"}])
        self.assertIn("10.1/x", seen_set.seen_set(root, conjoint=other))


class NormaliseTest(unittest.TestCase):
    def test_doi_case_and_prefix_variants_meet(self):
        want = "10.1016/j.ocecoaman.2017.12.017"
        for raw in ("10.1016/j.ocecoaman.2017.12.017", "10.1016/J.OCECOAMAN.2017.12.017",
                    "https://doi.org/10.1016/j.ocecoaman.2017.12.017",
                    "http://dx.doi.org/10.1016/J.Ocecoaman.2017.12.017",
                    "HTTPS://DOI.ORG/10.1016/j.ocecoaman.2017.12.017",
                    "doi:10.1016/j.ocecoaman.2017.12.017", "DOI: 10.1016/j.ocecoaman.2017.12.017",
                    "  10.1016/j.ocecoaman.2017.12.017 ", "10.1016/j.ocecoaman.2017.12.017.",
                    "10.1016/j.ocecoaman.2017.12.017,", "10.1016/j.ocecoaman.2017.12.017)"):
            self.assertEqual(seen_set.normalise(raw), want, raw)

    def test_a_closing_bracket_inside_a_doi_stays(self):
        self.assertEqual(seen_set.normalise("10.1002/(SICI)1097-0258(20000330)19:6"),
                         "10.1002/(sici)1097-0258(20000330)19:6")
        self.assertEqual(seen_set.normalise("10.1016/0165-1765(87)90003-X)."),
                         "10.1016/0165-1765(87)90003-x")

    def test_versions_of_one_deposit_meet(self):
        self.assertEqual(seen_set.normalise("10.6084/m9.figshare.7654321.v2"),
                         seen_set.normalise("10.6084/m9.figshare.7654321.v1"))
        # a journal DOI that ends in digits is left alone
        self.assertEqual(seen_set.normalise("10.1371/journal.pone.0235154"),
                         "10.1371/journal.pone.0235154")

    def test_osf_spellings_are_one_key(self):
        for raw in ("10.17605/osf.io/ab3cd", "10.17605/OSF.IO/AB3CD", "https://doi.org/10.17605/OSF.IO/AB3CD",
                    "osf.io/ab3cd", "https://osf.io/ab3cd", "http://www.osf.io/AB3CD/",
                    "https://osf.io/ab3cd/files/osfstorage", "https://osf.io/ab3cd/?view_only=0f1e2d",
                    "https://osf.io/ab3cd/#section", "ab3cd", "AB3CD"):
            self.assertEqual(seen_set.normalise(raw), "osf:ab3cd", raw)

    def test_osf_lookalikes_are_not_nodes(self):
        # preprint DOIs and server pages are not a deposit's node id
        self.assertEqual(seen_set.normalise("10.31219/osf.io/pghmx"), "10.31219/osf.io/pghmx")
        self.assertEqual(seen_set.normalise("https://osf.io/preprints/psyarxiv/abcde"),
                         "url:osf.io/preprints/psyarxiv/abcde")
        self.assertEqual(seen_set.normalise("https://osf.io/ab3cdef/"), "url:osf.io/ab3cdef")

    def test_other_urls_and_handles(self):
        self.assertEqual(seen_set.normalise("https://www.Example.org/a/b/?id=3#top"), "url:example.org/a/b/?id=3")
        self.assertEqual(seen_set.normalise("https://example.org/a/b/"), seen_set.normalise("http://example.org/a/b"))
        self.assertEqual(seen_set.normalise("hdl:21.15109/CONCORDA/HG87IZ"), "hdl:21.15109/concorda/hg87iz")


class CommittedLedgersTest(unittest.TestCase):
    def test_each_committed_ledger_is_read(self):
        for name, path in seen_set._paths(None).items():
            rows, keys = seen_set._read(path, seen_set.LEDGERS[name][1])
            self.assertGreater(rows, 0, name)
            self.assertGreater(len(keys), 0, name)


if __name__ == "__main__":
    unittest.main()
