"""The item-text gate's documented-gap exit (ruled 2026-12-22, irw#3564).

Option rows with `option_text` and no `resp` or `raw_resp` are a WARN when the
table's provenance row carries a `public_note` saying so, and a FAIL otherwise.
Runs validate_items.R and audit_batch.R against local CSVs: no network.

Named rtest_ so unittest discovery skips it: it needs Rscript, which the CI job
sets up after the Python suites. Run it as
    python -m unittest itemtext.tests.rtest_documented_gap -v
"""
import csv
import subprocess
import tempfile
import unittest
from pathlib import Path

SCRIPTS = (Path(__file__).resolve().parents[1]
           / ".claude/skills/irw-auto-itemtext/scripts")
COLS = ["table", "section_id", "item", "instrument", "instructions",
        "section_prompt", "item_text", "correct_response", "option_text"]
GAP_NOTE = ("The response options are printed in the source but their scoring "
            "is not, so the option wording cannot be joined to resp.")
OTHER_NOTE = "The English wording on this table was translated by IRW."


class DocumentedGap(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)
        self.batch = self.dir / "batch"
        self.batch.mkdir()
        self.respdir = self.dir / "resp"
        self.respdir.mkdir()
        with open(self.respdir / "t1.csv", "w", newline="") as f:
            w = csv.writer(f)
            w.writerow(["id", "item", "resp"])
            for i in range(6):
                for item in ("a", "b"):
                    w.writerow([i, item, i % 2])
        self.items = self.batch / "t1__items.csv"

    def tearDown(self):
        self.tmp.cleanup()

    def write_items(self, option_text=True, extra=None):
        cols = COLS + sorted(extra or {})
        with open(self.items, "w", newline="") as f:
            w = csv.writer(f)
            w.writerow(cols)
            for item in ("a", "b"):
                for opt in ("Yes", "No"):
                    row = {"table": "t1", "section_id": "t1_1", "item": item,
                           "instrument": "T", "instructions": "NA",
                           "section_prompt": "NA", "item_text": "Stem " + item,
                           "correct_response": "NA",
                           "option_text": opt if option_text else "NA"}
                    row.update({k: v(opt) for k, v in (extra or {}).items()})
                    w.writerow([row[c] for c in cols])

    def write_provenance(self, note, path=None):
        path = path or self.batch / "provenance.csv"
        with open(path, "w", newline="") as f:
            w = csv.writer(f)
            w.writerow(["table", "mapping_basis", "text_source", "source_ref",
                        "note", "public_note", "uploaded"])
            w.writerow(["t1", "data_labels", "study_materials", "x", "y", note, ""])
        return path

    def validate(self, *extra):
        r = subprocess.run(
            ["Rscript", str(SCRIPTS / "validate_items.R"), "t1", str(self.items),
             "--resp-csv", str(self.respdir / "t1.csv"), *extra],
            capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, msg=r.stdout + r.stderr)
        return r.stdout.split("=== Resp set check ===")[1]

    def audit(self, *extra):
        out = self.dir / "report.csv"
        r = subprocess.run(
            ["Rscript", str(SCRIPTS / "audit_batch.R"), str(self.batch), str(out),
             "--resp-dir", str(self.respdir), *extra],
            capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, msg=r.stdout + r.stderr)
        with open(out, newline="") as f:
            return next(csv.DictReader(f))

    def test_no_note_fails(self):
        self.write_items()
        out = self.validate()
        self.assertIn("FAIL: no resp values at all", out)
        self.assertIn("public_note", out)
        self.assertEqual(self.audit()["status"], "FAIL")

    def test_note_that_says_so_warns(self):
        self.write_items()
        self.write_provenance(GAP_NOTE)
        out = self.validate()
        self.assertIn("WARN: option rows carry option_text", out)
        self.assertNotIn("FAIL", out)
        row = self.audit()
        self.assertEqual(row["status"], "WARN")
        self.assertIn("documented gap", row["note"])

    def test_provenance_flag(self):
        self.write_items()
        p = self.write_provenance(GAP_NOTE, self.dir / "itemtext_provenance.csv")
        self.assertIn("FAIL", self.validate())
        self.assertIn("WARN", self.validate("--provenance", str(p)))
        self.assertEqual(self.audit("--provenance", str(p))["status"], "WARN")

    def test_note_about_something_else_fails(self):
        self.write_items()
        self.write_provenance(OTHER_NOTE)
        self.assertIn("FAIL: no resp values at all", self.validate())
        self.assertEqual(self.audit()["status"], "FAIL")

    def test_blank_note_fails(self):
        self.write_items()
        self.write_provenance("")
        self.assertIn("FAIL: no resp values at all", self.validate())

    def test_no_option_text_still_fails_with_a_note(self):
        # Nothing to document: the table has no option wording at all.
        self.write_items(option_text=False)
        self.write_provenance(GAP_NOTE)
        self.assertIn("FAIL: no resp values at all", self.validate())
        self.assertEqual(self.audit()["status"], "FAIL")

    def test_scored_table_unchanged(self):
        self.write_items(extra={"resp": lambda o: 1 if o == "Yes" else 0})
        self.write_provenance(GAP_NOTE)
        out = self.validate()
        self.assertIn("PASS: resp sets match exactly", out)
        self.assertNotIn("WARN", out)

    def test_raw_resp_table_unchanged(self):
        self.write_items(extra={"raw_resp": lambda o: o[0]})
        out = self.validate()
        self.assertIn("using `raw_resp`", out)
        self.assertNotIn("FAIL", out)


if __name__ == "__main__":
    unittest.main()
