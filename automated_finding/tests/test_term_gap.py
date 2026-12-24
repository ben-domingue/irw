import os
import tempfile
import unittest

from automated_finding import term_gap as G


TAGS = [
    {"table": "a2020_dass", "construct name": "Depression Anxiety Stress Scales (DASS-21)", "construct type": "Affective/mental health"},
    {"table": "a2020_dass_w2", "construct name": "DASS-21 depression subscale", "construct type": "Affective/mental health"},
    {"table": "b2021_dass", "construct name": "DASS-21", "construct type": "Affective/mental health"},
    {"table": "c2022_grit", "construct name": "Short Grit Scale (Grit-S)", "construct type": "Personality"},
    {"table": "d2023_ut", "construct name": "UTAUT performance expectancy", "construct type": "Opinion/attitude"},
    {"table": "e2023_ut", "construct name": "Performance expectancy (UTAUT)", "construct type": "Opinion/attitude"},
]


class CoreTest(unittest.TestCase):
    def test_generic_words_are_dropped(self):
        self.assertEqual(G.core("Grit Scale"), "grit")
        self.assertEqual(G.core("questionnaire data"), "")

    def test_match_is_whole_word(self):
        cores = G.term_cores({"grit scale"})
        self.assertTrue(G.is_matched("Short Grit Scale (Grit-S)", cores))
        self.assertFalse(G.is_matched("Gritty texture rating", cores))


class AcronymTest(unittest.TestCase):
    def test_counts_studies_not_tables(self):
        rows = G.find_acronyms(TAGS, set(), min_studies=2)
        got = {r["candidate"]: r["n_studies"] for r in rows}
        self.assertEqual(got["DASS-21"], 2)   # a2020 has two tables
        self.assertEqual(got["UTAUT"], 2)

    def test_searched_acronym_is_left_out(self):
        rows = G.find_acronyms(TAGS, {"dass-21 depression"}, min_studies=2)
        self.assertNotIn("DASS-21", [r["candidate"] for r in rows])

    def test_substring_is_not_a_search(self):
        # "utaut2" was searched; "UTAUT" was not.
        self.assertFalse(G.acronym_searched("UTAUT", {"utaut2 model"}))
        self.assertTrue(G.acronym_searched("UTAUT", {"the utaut model"}))

    def test_stoplisted_tokens_are_not_acronyms(self):
        tags = [{"table": f"s{i}_x", "construct name": "NA"} for i in range(5)]
        self.assertEqual(G.find_acronyms(tags, set(), min_studies=2), [])


class NameTest(unittest.TestCase):
    NAMES = {"DASS-21": ["Depression Anxiety Stress Scales"],
             "MAAS": ["Mindful Attention Awareness Scale",
                      "Maternal Antenatal Attachment Scale"],
             "TIPI": ["Ten-Item Personality Inventory"]}

    def rows(self, *acronyms):
        return [{"kind": "acronym", "candidate": a, "n_studies": n,
                 "example_tables": ""} for a, n in acronyms]

    def test_gaps_sort_before_more_common_acronyms_searched_by_name(self):
        repo = {"depression anxiety stress", "mindful attention awareness scale"}
        got = G.add_names(self.rows(("DASS-21", 21), ("MAAS", 8), ("TIPI", 8), ("XYZ", 4)),
                          self.NAMES, repo | {"ten-item personality inventory"}, repo)
        self.assertEqual([(r["candidate"], r["name_searched"]) for r in got], [
            ("MAAS", "no"), ("TIPI", "journals only"), ("XYZ", "no name on file"),
            ("DASS-21", "yes"), ("MAAS", "yes")])
        self.assertEqual(got[0]["full_name"], "Maternal Antenatal Attachment Scale")

    def test_a_broader_term_is_not_the_name(self):
        self.assertFalse(G.name_searched("Beck Depression Inventory", {"depression"}))
        self.assertTrue(G.name_searched("Beck Depression Inventory", {"beck depression"}))

    def test_journal_rows_are_not_repo_terms(self):
        with tempfile.TemporaryDirectory() as d:
            log = os.path.join(d, "log.csv")
            with open(log, "w", encoding="utf-8") as f:
                f.write("date,query,output_file,notes\n"
                        "2026-08-12,grit,pmc_batch4_triage.csv,x\n"
                        "2026-08-12,hope,runs/a.csv,PLOS batch\n"
                        "2026-08-12,trust,runs/b.csv,repos sweep, with a stray comma\n")
            self.assertEqual(G.load_repo_terms(log), {"trust"})
            self.assertEqual(G.load_terms(log), {"grit", "hope", "trust"})

    def test_names_file_is_well_formed(self):
        here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        names = G.load_names(os.path.join(here, "instrument_names.csv"))
        for a, full in names.items():
            self.assertTrue(all(f and f.strip() == f for f in full), a)
            self.assertEqual(len(full), len(set(full)), a)


class PhraseTest(unittest.TestCase):
    def test_only_unmatched_tables_contribute(self):
        cores = G.term_cores({"grit", "dass-21"})
        rows = G.find_phrases(TAGS, cores, min_studies=2, top=50)
        got = {r["candidate"] for r in rows}
        self.assertIn("performance expectancy", got)
        self.assertNotIn("grit", got)

    def test_type_coverage(self):
        cores = G.term_cores({"grit"})
        cov = {k: (n, u) for k, n, u in G.type_coverage(TAGS, cores)}
        self.assertEqual(cov["Personality"], (1, 0))
        self.assertEqual(cov["Opinion/attitude"], (2, 2))


if __name__ == "__main__":
    unittest.main()
