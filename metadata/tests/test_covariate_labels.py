"""Tests for metadata/covariate_labels/build.py (#1775), plus checks on the
committed metadata/covariate_labels.csv. Run as a script, like
test_config_parity.py:

    python metadata/tests/test_covariate_labels.py -v
"""
import csv
import importlib.util
import json
import sys
import subprocess
import os
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
META = HERE.parent
spec = importlib.util.spec_from_file_location("covlab_build", META / "covariate_labels" / "build.py")
cb = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cb)

SCRIPT = '''
MAP = {"GENERO": "cov_gender", "CURSO": "cov_grade", "CENTRO": "cov_school",
       "SEXO": "cov_sex", "EDU": "cov_education", "INST": "cov_hospital", "TIPO": "cov_school_type"}
'''


def read(kind_labels, counts, columns=None):
    return {"ev": "read", "kind": "read_sav", "path": "/tmp/x.sav",
            "columns": columns if columns is not None else sorted(set(kind_labels) | set(counts)),
            "value_labels": kind_labels, "counts": counts}


def cov(values, counts, basis="ids"):
    return {"dtype": "float64", "n_unique": len(values), "values": values,
            "count_basis": basis, "counts": counts}


def write(table, covs):
    return {"ev": "write", "path": f"/x/{table}.csv", "ncol": 9, "has_item": True, "covs": covs}


class BuildTest(unittest.TestCase):
    def run_build(self, events, live=("t1",), rules=()):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            (d / "data").mkdir()
            (d / "logs").mkdir()
            (d / "data" / "s.py").write_text(SCRIPT)
            with open(d / "logs" / "s.jsonl", "w") as f:
                for e in events:
                    f.write(json.dumps(e) + "\n")
            rows, record, flagged = cb.build(d / "logs", set(live), list(rules), d / "data")
        return rows, {(r["table"], r["covariate"]): r for r in record}, flagged

    def test_verbatim_labels_for_shipped_codes_only(self):
        rows, rec, _ = self.run_build([
            read({"GENERO": {"1.0": "hombre", "2.0": "mujer", "9.0": "no contesta"}},
                 {"GENERO": {"1": 10, "2": 12, "9": 1}}),
            write("t1", {"cov_gender": cov(["1", "2"], {"1": 10, "2": 11})}),
        ])
        self.assertEqual([(r["code"], r["label"]) for r in rows], [("1", "hombre"), ("2", "mujer")])
        self.assertEqual(rec[("t1", "cov_gender")]["status"], "included")

    def test_swapped_codes_are_left_out(self):
        # source 1 = 30 rows, 2 = 10 rows; the table ships 1 on 10 ids and 2 on 30: a swap
        rows, rec, _ = self.run_build([
            read({"SEXO": {"1": "male", "2": "female"}}, {"SEXO": {"1": 30, "2": 10}}),
            write("t1", {"cov_sex": cov(["1", "2"], {"1": 10, "2": 30})}),
        ])
        self.assertEqual(rows, [])
        self.assertIn("recoded", rec[("t1", "cov_sex")]["reason"])

    def test_zero_one_recode_is_left_out(self):
        rows, rec, _ = self.run_build([
            read({"SEXO": {"1": "male", "2": "female"}}, {"SEXO": {"1": 30, "2": 10}}),
            write("t1", {"cov_sex": cov(["0", "1"], {"0": 30, "1": 10})}),
        ])
        self.assertEqual(rows, [])
        self.assertEqual(rec[("t1", "cov_sex")]["status"], "excluded")

    def test_partial_coverage_recorded(self):
        rows, rec, _ = self.run_build([
            read({"EDU": {"1": "primary", "2": "secondary", "3": "tertiary"}},
                 {"EDU": {"1": 5, "2": 5, "3": 5, "4": 2}}),
            write("t1", {"cov_education": cov(["1", "2", "3", "4"], {"1": 5, "2": 5, "3": 5, "4": 2})}),
        ])
        self.assertEqual([r["code"] for r in rows], ["1", "2", "3"])
        self.assertEqual(rec[("t1", "cov_education")]["unlabelled_codes"], "4")

    def test_unlabelled_majority_code_is_left_out(self):
        # the cassidy_2024_* shape (#3203): 1 of 2 shipped codes labelled passes rule (b)
        # at exactly half, but the unlabelled code carries 216 of 250 respondents
        rows, rec, _ = self.run_build([
            read({"EDU": {"1": "Arab, Black, Mixed or multiple ethnicities, Other", "3": "White", "6": "x"}},
                 {"EDU": {"1": 30, "2": 216, "3": 3}}),
            write("t1", {"cov_education": cov(["1", "2", "3"], {"1": 30, "2": 216, "3": 3})}),
        ])
        self.assertEqual(rows, [])
        r = rec[("t1", "cov_education")]
        self.assertEqual(r["status"], "excluded")
        self.assertIn("87% of respondents", r["reason"])
        self.assertEqual(r["unlabelled_codes"], "2")

    def test_unlabelled_minority_code_is_kept(self):
        # the same shape under the threshold: rule (d) must not fire at exactly half
        rows, rec, _ = self.run_build([
            read({"EDU": {"1": "primary", "2": "secondary"}}, {"EDU": {"1": 5, "2": 5, "3": 10}}),
            write("t1", {"cov_education": cov(["1", "2", "3"], {"1": 5, "2": 5, "3": 10})}),
        ])
        self.assertEqual([r["code"] for r in rows], ["1", "2"])
        self.assertEqual(rec[("t1", "cov_education")]["status"], "included")

    def test_named_institutions_withheld(self):
        rows, rec, flagged = self.run_build(
            [read({"CENTRO": {"1": "Ceip Esteiro", "2": "Recimil"}}, {"CENTRO": {"1": 3, "2": 4}}),
             write("t1", {"cov_school": cov(["1", "2"], {"1": 3, "2": 4})})],
            rules=[{"table_pattern": "t*", "covariate": "cov_school", "decision": "withhold"}])
        self.assertEqual({r["label"] for r in rows}, {cb.WITHHELD_LABEL})
        self.assertEqual([r["code"] for r in rows], ["1", "2"])
        self.assertEqual(rec[("t1", "cov_school")]["status"], "withheld")
        self.assertEqual(flagged, [])

    def test_unreviewed_institution_withheld_and_flagged(self):
        rows, _, flagged = self.run_build([
            read({"INST": {"1": "St Mary's", "2": "General"}}, {"INST": {"1": 3, "2": 4}}),
            write("t1", {"cov_hospital": cov(["1", "2"], {"1": 3, "2": 4})}),
        ])
        self.assertEqual({r["label"] for r in rows}, {cb.WITHHELD_LABEL})
        self.assertEqual(flagged, [("t1", "cov_hospital")])

    def test_label_heuristic_flags_institution_lists(self):
        labels = {"1": "Universiti Sains Malaysia", "2": "University of Malaya", "3": "IIUM university"}
        self.assertTrue(cb.institution_flag("cov_campus_x", labels))
        self.assertTrue(cb.institution_flag("cov_uni", labels))
        self.assertFalse(cb.institution_flag("cov_education",
                                             {"1": "Primary", "2": "High school", "3": "University degree"}))

    def test_reviewed_publish_keeps_labels(self):
        rows, _, flagged = self.run_build(
            [read({"TIPO": {"1": "public", "2": "private"}}, {"TIPO": {"1": 3, "2": 4}}),
             write("t1", {"cov_school_type": cov(["1", "2"], {"1": 3, "2": 4})})],
            rules=[{"table_pattern": "t1", "covariate": "cov_school_type", "decision": "publish"}])
        self.assertEqual([r["label"] for r in rows], ["public", "private"])
        self.assertEqual(flagged, [])

    def test_not_live_and_strings_skipped(self):
        rows, rec, _ = self.run_build([
            read({"GENERO": {"1": "hombre", "2": "mujer"}}, {"GENERO": {"1": 1, "2": 1}}),
            write("gone", {"cov_gender": cov(["1", "2"], {"1": 1, "2": 1})}),
            write("t1", {"cov_gender": cov(["hombre", "mujer"], {"hombre": 1, "mujer": 1})}),
        ])
        self.assertEqual(rows, [])
        # a table that is not live leaves no trace; a covariate shipped as label
        # text is recorded as `text` so audit_gaps.py reads it as looked-at,
        # nothing owed (#3754)
        self.assertEqual(list(rec), [("t1", "cov_gender")])
        self.assertEqual(rec[("t1", "cov_gender")]["status"], "text")
        self.assertEqual(rec[("t1", "cov_gender")]["n_labelled"], 0)

    def test_a_column_without_labels_is_recorded(self):
        # dropped in silence, these made a harvested table read as never_examined
        _, rec, _ = self.run_build([
            read({}, {}),
            write("t1", {"cov_sex": cov(["1", "2"], {"1": 1, "2": 1}),
                         "cov_age": {"dtype": "float64", "n_unique": 61}}),
        ])
        self.assertEqual(rec[("t1", "cov_sex")]["reason"], cb.NO_LABELS)
        self.assertEqual(rec[("t1", "cov_age")]["reason"], "61 distinct values: not a coded categorical")
        self.assertEqual({r["status"] for r in rec.values()}, {"excluded"})

    def test_which_names_hold_numbers(self):
        for name in ("cov_age", "cov_child_age", "cov_year", "cov_completion_time_s", "cov_repeated_row"):
            self.assertTrue(cb.NUMBER_NAME_RX.search(name), name)
        for name in ("cov_age_group", "cov_sex", "cov_language", "cov_wage", "cov_year_group"):
            self.assertFalse(cb.NUMBER_NAME_RX.search(name), name)

    def test_audit_reads_the_same_phrase(self):
        text = (Path(cb.__file__).parent / "audit_gaps.py").read_text()
        self.assertIn(f'NOT_CODED = "{cb.NOT_CODED}"', text)

    def test_a_log_with_no_file_read_settles_nothing(self):
        _, rec, _ = self.run_build([write("t1", {"cov_sex": cov(["1", "2"], {"1": 1, "2": 1})})])
        self.assertEqual(rec, {})

    def test_second_file_unlabelled_is_left_out(self):
        # two studies feed cov_gender; only the first file labels its column
        rows, rec, _ = self.run_build([
            read({"GENERO": {"1": "hombre", "2": "mujer"}}, {"GENERO": {"1": 30, "2": 30}}),
            read({}, {}, columns=["GENERO", "x"]),
            write("t1", {"cov_gender": cov(["1", "2"], {"1": 20, "2": 20})}),
        ])
        self.assertEqual(rows, [])
        self.assertIn("another file", rec[("t1", "cov_gender")]["reason"])

    def test_other_mapped_column_unlabelled_is_left_out(self):
        script = 'A = {"GENERO": "cov_gender"}\nB = {"SEX2": "cov_gender"}\n'
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            (d / "data").mkdir()
            (d / "logs").mkdir()
            (d / "data" / "s.py").write_text(script)
            with open(d / "logs" / "s.jsonl", "w") as f:
                for e in (read({"GENERO": {"1": "hombre", "2": "mujer"}}, {"GENERO": {"1": 30, "2": 30}}),
                          read({}, {}, columns=["SEX2"]),
                          write("t1", {"cov_gender": cov(["1", "2"], {"1": 20, "2": 20})})):
                    f.write(json.dumps(e) + "\n")
            rows, record, _ = cb.build(d / "logs", {"t1"}, [], d / "data")
        self.assertEqual(rows, [])
        self.assertIn("SEX2", record[0]["reason"])

    def test_missing_only_labels_excluded(self):
        rows, rec, _ = self.run_build([
            read({"EDU": {"-9": "Missing", "99": "No answer"}}, {"EDU": {"1": 3, "2": 4, "-9": 1}}),
            write("t1", {"cov_education": cov(["-9", "1", "2"], {"1": 3, "2": 4, "-9": 1})}),
        ])
        self.assertEqual(rows, [])


class ManualPairsTest(unittest.TestCase):
    M = dict(script="data/x.R", source_file="a.dta", source_column="sex")

    def test_manual_pairs_added_for_live_tables_only(self):
        rows, rec = [], []
        cb.add_manual(rows, rec, [dict(self.M, table="t1", covariate="cov_sex", code="2.0", label=" Female "),
                                  dict(self.M, table="t9", covariate="cov_sex", code="1", label="Male")], {"t1"})
        self.assertEqual(rows, [dict(table="t1", covariate="cov_sex", code="2", label="Female")])
        self.assertEqual(rec[0]["status"], "included")

    def test_manual_pair_replaces_the_no_labels_record(self):
        rows, record = [], [dict(table="t1", covariate="cov_x", status="excluded", reason=cb.NO_LABELS)]
        manual = [dict(table="t1", covariate="cov_x", code="1", label="Yes", script="data/a.py",
                       source_file="readme.txt", source_column="X")]
        cb.add_manual(rows, record, manual, {"t1"})
        self.assertEqual([r["status"] for r in record], ["included"])

    def test_harvested_pair_wins(self):
        rows = [dict(table="t1", covariate="cov_sex", code="1", label="hombre")]
        cb.add_manual(rows, [], [dict(self.M, table="t1", covariate="cov_sex", code="1", label="Male")], {"t1"})
        self.assertEqual([r["label"] for r in rows], ["hombre"])


spec_p = importlib.util.spec_from_file_location("covlab_promote", META / "covariate_labels" / "promote_pending.py")
pp = importlib.util.module_from_spec(spec_p)
spec_p.loader.exec_module(pp)


class HookTest(unittest.TestCase):
    def test_a_table_saved_with_write_text_is_logged_under_its_path(self):
        code = ("import sys, pandas as pd\nfrom pathlib import Path\n"
                "x = pd.DataFrame({'id': [1, 2], 'item': 'a', 'resp': 1, 'cov_sex': [1, 2]})\n"
                "Path(sys.argv[1], 't1.csv').write_text(x.to_csv(index=False))\n")
        with tempfile.TemporaryDirectory() as d:
            log = Path(d) / "log.jsonl"
            env = dict(os.environ, COVLAB_LOG=str(log), PYTHONPATH=str(Path(cb.__file__).parent / "hook"))
            subprocess.run([sys.executable, "-c", code, d], env=env, check=True)
            _, writes = cb.load_log(log)
        self.assertEqual(list(writes), ["t1"])
        self.assertEqual(writes["t1"]["covs"]["cov_sex"]["values"], ["1", "2"])


class CarryOverTest(unittest.TestCase):
    """A table harvested on another machine keeps its committed rows."""

    def test_only_live_tables_the_build_has_nothing_on(self):
        def rec(t):
            return dict(table=t, covariate="cov_sex")
        def row(t):
            return dict(table=t, covariate="cov_sex", code="1", label="old")
        rows, record = [dict(row("here"), label="new")], [rec("here")]
        old = ("here", "elsewhere", "withdrawn")
        kept = cb.carry_over(rows, record, [row(t) for t in old], [rec(t) for t in old],
                             {"here", "elsewhere"})
        self.assertEqual(kept, {"elsewhere"})
        self.assertEqual([(r["table"], r["label"]) for r in rows], [("elsewhere", "old"), ("here", "new")])
        self.assertEqual([r["table"] for r in record], ["elsewhere", "here"])


class PendingTest(unittest.TestCase):
    """build.py --pending for not-yet-live tables, and stage 23 promoting them (#3953)."""

    def test_pending_builds_only_tables_that_are_not_live(self):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            (d / "data").mkdir()
            (d / "logs").mkdir()
            (d / "data" / "s.py").write_text(SCRIPT)
            ev = [read({"GENERO": {"1": "hombre", "2": "mujer"}}, {"GENERO": {"1": 10, "2": 12}}),
                  write("old", {"cov_gender": cov(["1", "2"], {"1": 4, "2": 5})}),
                  write("new", {"cov_gender": cov(["1", "2"], {"1": 6, "2": 7})})]
            with open(d / "logs" / "s.jsonl", "w") as f:
                for e in ev:
                    f.write(json.dumps(e) + "\n")
            tables, rows, record, _ = cb.build_pending(d / "logs", ["s"], {"old"}, [], d / "data")
            pend, pend_cov = d / "p.csv", d / "pc.csv"
            cb.write_csv(pend, [dict(table="new", covariate="cov_x", code="1", label="stale"),
                                dict(table="other", covariate="cov_x", code="1", label="kept")], cb.COLUMNS)
            cb.merge_pending(tables, rows, record, pend, pend_cov)
            got = cb.read_csv(pend)
        self.assertEqual(tables, {"new"})
        self.assertEqual([(r["table"], r["covariate"], r["label"]) for r in got],
                         [("new", "cov_gender", "hombre"), ("new", "cov_gender", "mujer"), ("other", "cov_x", "kept")])

    def test_promote_moves_live_tables_and_keeps_the_rest(self):
        lab = lambda t, c, k, v: dict(table=t, covariate=c, code=k, label=v)
        rec = lambda t, c: dict(table=t, covariate=c, script="data/s.py", source_column="X", status="included",
                                reason="", n_codes="1", n_labelled="1", unlabelled_codes="")
        live = {"a", "b", "new"}
        labels = [lab("a", "cov_x", "1", "live wins")]
        coverage = [rec("a", "cov_x")]
        pending = [lab("a", "cov_x", "1", "pending loses"), lab("new", "cov_y", "1", "yes"),
                   lab("later", "cov_y", "1", "wait")]
        pending_cov = [rec("a", "cov_x"), rec("new", "cov_y"), rec("later", "cov_y")]
        manual = [dict(table="b", covariate="cov_m", code="2", label="hand", script="data/b.py",
                       source_file="b.sav", source_column="M")]
        labels, coverage, pending, pending_cov, moved = pp.promote(live, labels, coverage, pending, pending_cov,
                                                                   manual)
        self.assertEqual(moved, {"a", "new"})
        self.assertEqual([(r["table"], r["label"]) for r in labels],
                         [("a", "live wins"), ("b", "hand"), ("new", "yes")])
        self.assertEqual(sorted((r["table"], r["covariate"]) for r in coverage),
                         [("a", "cov_x"), ("b", "cov_m"), ("new", "cov_y")])
        self.assertEqual([r["table"] for r in pending + pending_cov], ["later", "later"])
        # idempotent: a second run changes nothing
        again = pp.promote(live, list(labels), list(coverage), pending, pending_cov, manual)
        self.assertEqual(again[:4], (labels, coverage, pending, pending_cov))


    def test_promote_drops_tables_that_are_no_longer_live(self):
        lab = lambda t: dict(table=t, covariate="cov_x", code="1", label="l")
        rec = lambda t: dict(table=t, covariate="cov_x")
        manual = [dict(table="gone", covariate="cov_x", code="1", label="l", script="data/g.py",
                       source_file="g.csv", source_column="")]
        labels, coverage, pending, pending_cov, moved = pp.promote(
            {"a"}, [lab("a"), lab("gone")], [rec("a"), rec("gone")], [lab("later")], [rec("later")], manual)
        self.assertEqual([r["table"] for r in labels + coverage], ["a", "a"])
        self.assertEqual([r["table"] for r in pending + pending_cov], ["later", "later"])
        self.assertEqual(moved, set())


class CommittedPendingTest(unittest.TestCase):
    """pending.csv holds only tables that are not live: stage 23 empties the rest."""

    def test_pending_tables_are_not_live(self):
        with open(META / "metadata.csv", encoding="utf-8-sig", newline="") as f:
            live = {r["table"] for r in csv.DictReader(f)}
        for name in ("pending.csv", "pending_coverage.csv"):
            rows = cb.read_csv(META / "covariate_labels" / name)
            self.assertEqual({r["table"] for r in rows} & live, set(), name)


class TwoWritersTest(unittest.TestCase):
    """Two scripts that write one table name: only the one that built the live table counts (#4222)."""

    def test_the_script_with_the_live_columns_is_used(self):
        with tempfile.TemporaryDirectory() as d:
            logs = Path(d)
            for stem, covs in (("old", ["cov_a", "cov_b"]), ("new", ["cov_a", "cov_c"]), ("solo", ["cov_z"])):
                table = "t2" if stem == "solo" else "t1"
                (logs / f"{stem}.jsonl").write_text(json.dumps(
                    {"ev": "write", "path": f"/x/{table}.csv", "has_item": True, "covs": {c: {} for c in covs}}) + "\n")
            self.assertEqual(cb.other_writers(logs, {"t1": {"cov_a", "cov_b"}, "t2": {"cov_q"}}), {("new", "t1")})
            # neither matches: nothing is dropped, so the duplicate test below still reports it
            self.assertEqual(cb.other_writers(logs, {"t1": {"cov_x"}}), set())


class CommittedTableTest(unittest.TestCase):
    """The CSV the repo ships, against the rules build.py promises."""

    @classmethod
    def setUpClass(cls):
        with open(META / "covariate_labels.csv", encoding="utf-8", newline="") as f:
            r = csv.DictReader(f)
            cls.cols = r.fieldnames
            cls.rows = list(r)
        with open(META / "metadata.csv", encoding="utf-8-sig", newline="") as f:
            cls.live = {r["table"] for r in csv.DictReader(f)}
        with open(META / "covariate_labels" / "institutions.csv", encoding="utf-8", newline="") as f:
            cls.rules = list(csv.DictReader(f))

    def test_schema(self):
        self.assertEqual(self.cols, cb.COLUMNS)

    def test_no_duplicate_keys_and_no_blanks(self):
        keys = [(r["table"], r["covariate"], r["code"]) for r in self.rows]
        self.assertEqual(len(keys), len(set(keys)))
        for r in self.rows:
            self.assertTrue(all(r[c].strip() for c in cb.COLUMNS), r)
            self.assertTrue(r["covariate"].startswith("cov_"), r)

    def test_tables_are_live(self):
        self.assertEqual({r["table"] for r in self.rows} - self.live, set())

    def test_withheld_institutions_carry_no_names(self):
        for r in self.rows:
            if cb.institution_decision(r["table"], r["covariate"], self.rules) == "withhold":
                self.assertEqual(r["label"], cb.WITHHELD_LABEL, r)

    def test_ruled_cases_present(self):
        got = {(r["table"], r["covariate"]): r["label"] for r in self.rows if r["code"] == "1"}
        self.assertEqual(got.get(("estevez_2021_motiv", "cov_gender")), "hombre")
        self.assertEqual(got.get(("estevez_2021_motiv", "cov_school")), cb.WITHHELD_LABEL)


if __name__ == "__main__":
    unittest.main()
