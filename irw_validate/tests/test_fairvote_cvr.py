"""fairvote_cvr.py strips leading and trailing whitespace from cov_ values and from nothing else (#3024)."""
import csv
import importlib.util
import tempfile
import unittest
from pathlib import Path

_spec = importlib.util.spec_from_file_location(
    "fairvote_cvr", Path(__file__).resolve().parents[2] / "data" / "rankings" / "fairvote_cvr.py")
fv = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(fv)

META = {"table": "rcv_town_20221108_council", "collection": "10.7910/DVN/AMK8PJ", "method": "irv",
        "file_id": "0", "dataset_version": "1"}


class CovWhitespace(unittest.TestCase):
    def test_cov_values_are_stripped(self):
        rows = [["ballotID", "rank1", "rank2", "precinct", "precinctPortion"],
                ["1", "Alpha", "Beta", "P1", "P1 - Early - 1 "],
                ["2", "Beta", "skipped", "P1", "P1 - Early - 1"],
                ["3", "skipped", "skipped", "P1 ", " P1 - Early - 1"]]
        with tempfile.TemporaryDirectory() as d:
            src = Path(d) / "Town_20221108_CityCouncil.tab"
            with open(src, "w", newline="", encoding="utf-8") as f:
                csv.writer(f, delimiter="\t", lineterminator="\n").writerows(rows)
            out, design, warn = fv.convert(src, META)
        self.assertEqual({r["cov_precinct_portion"] for r in out}, {"P1 - Early - 1"})
        # id, item and resp are untouched: same rows as before the change.
        self.assertEqual([(r["id"], r["item"], r["resp"]) for r in out], [(1, "c01", 1), (1, "c02", 2), (2, "c02", 1)])
        # The unmarked ballot 3 sits in precinct "P1 ", the same precinct as the marked ballots once stripped.
        self.assertEqual(design["n_ballots_eligible_est"], 3)
        self.assertEqual(warn, [])


class MergeManifest(unittest.TestCase):
    """A second deposit repeats files already built (JFM3UW, December 2026); the recorded row must stay."""
    @staticmethod
    def row(table, md5, collection="A", filename=None):
        return {"table": table, "filename": filename or f"{table}.tab", "file_id": "1", "collection": collection,
                "dataset_version": "1", "method": "irv", "filesize": "1", "md5": md5}

    def test_recorded_rows_stay_and_new_ones_are_added(self):
        old = [self.row("t1", "x"), self.row("t2", "y"), self.row("t3", "z")]
        rows, new, notes = fv.merge_manifest(
            old, [self.row("t1", "x"), self.row("t1", "x", "B"), self.row("t2", "changed", "B"), self.row("t0", "n", "B")])
        self.assertEqual([r["table"] for r in rows], ["t0", "t1", "t2", "t3"])
        self.assertEqual(rows[1:], old)
        self.assertEqual(new, ["t0"])
        self.assertEqual(len(notes), 2)  # t2's bytes differ; t3 is gone

    def test_two_files_with_one_name_stop(self):
        with self.assertRaises(AssertionError):
            fv.merge_manifest([self.row("t1", "x")], [self.row("t1", "y", filename="other.tab")])


class NewDeposits2026(unittest.TestCase):
    """What FairVote's 2025+ deposit added (#4153)."""

    def test_round_totals_are_told_from_ballots_by_header(self):
        self.assertTrue(fv.is_round_totals("candidate\tr1_active_percent\tr1_count\tr1_transfer\n"))
        self.assertFalse(fv.is_round_totals('"ballotID"\t"rank1"\t"rank2"\n'))

    def test_identifiers_and_candidate_names_are_not_covariates(self):
        rows = [["Audit Number", "Tabulator CVR", "Precinct", "rank1_ambiguous_candidates",
                 "rank1_overvote_candidates", "rank1", "rank2"],
                ["1", "ab", "38", "Beta", "", "Alpha", "Beta"]]
        with tempfile.TemporaryDirectory() as d:
            src = Path(d) / "Town_20261103_Council.tab"
            with open(src, "w", newline="") as f:
                csv.writer(f, delimiter="\t").writerows(rows)
            out, _, _ = fv.convert(src, META)
        self.assertEqual({k for r in out for k in r if k.startswith("cov_")}, {"cov_precinct"})

    def test_record_numbers_are_not_covariates(self):
        for name in ("cvr", "vote", "id1", "id3", "Unnamed..0", "Cast Vote Record", "Cast.Vote.Record"):
            with tempfile.TemporaryDirectory() as d:
                src = Path(d) / "Town_20261103_Council.tab"
                with open(src, "w", newline="") as f:
                    csv.writer(f, delimiter="\t").writerows([[name, "Precinct", "rank1"], ["7", "38", "Alpha"]])
                out, _, _ = fv.convert(src, META)
            self.assertEqual({k for k in out[0] if k.startswith("cov_")}, {"cov_precinct"}, name)

    def test_long_dc_names_fit(self):
        self.assertEqual(fv.table_name("WashingtonDC_20261103_Delegate_to_USHouse.tab"),
                         "rcv_washingtondc_20261103_delegate")
        self.assertEqual(fv.table_name("WashingtonDC_20261103_EducationBoardWard6.tab"),
                         "rcv_washingtondc_20261103_boeward6")


if __name__ == "__main__":
    unittest.main()
