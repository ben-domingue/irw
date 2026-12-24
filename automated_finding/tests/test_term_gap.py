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
