"""repo_term_scout.py: telling an instrument from its acronym's other meanings (irw#4100)."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import repo_term_scout as S  # noqa: E402
from irw_discover_updated import Hit  # noqa: E402

NAMES = {"TIPI": ["Ten-Item Personality Inventory"],
         "DASS-21": ["Depression Anxiety Stress Scales"]}


class ScoutTest(unittest.TestCase):
    def test_on_target(self):
        for title, names, want in [
                ("TIPI valve hardware drawings", NAMES["TIPI"], False),
                ("Personality and voting, 2024", NAMES["TIPI"], True),
                ("Validation of the TIPI in Peru", NAMES["TIPI"], True),
                ("<p>Depression among nurses</p>", NAMES["DASS-21"], True),
                ("Table_2_Depressive symptoms in China", NAMES["DASS-21"], True),
                ("Personality of coaches", ["Big Five Inventory :: personality"], True),
                ("Personality of coaches", ["Big Five Inventory"], False),
                ("DASS-21 rock samples", NAMES["DASS-21"], False)]:
            self.assertEqual(S.on_target(title, names), want, title)

    def test_names_for_accepts_acronym_or_name(self):
        self.assertEqual(S.names_for("TIPI", NAMES), NAMES["TIPI"])
        self.assertEqual(S.names_for("ten item personality inventory", NAMES), NAMES["TIPI"])
        self.assertEqual(S.names_for("generative AI", NAMES), [])
        big = {"BFI-10": ["Big Five Inventory :: personality"]}
        self.assertEqual(S.names_for("Big Five Inventory", big), big["BFI-10"])

    def test_attachments_are_files_of_a_paper(self):
        for title, want in [("Table_1_Female sex.docx", True), ("Data_Sheet_1_Music", True),
                            ("Additional file 2 of Grit", True), ("41598_MOESM1_ESM", True),
                            ("Table tennis motivation", False), ("Image rating data", False)]:
            self.assertEqual(bool(S._ATTACHMENT.search(title)), want, title)

    def test_summary_counts_new_hits_only(self):
        hits = [Hit("z", "TIPI valve", "u1"), Hit("z", "Personality data", "u2"),
                Hit("z", "Additional file 3 of Personality traits", "u3"),
                Hit("z", "Another TIPI valve", "u4"), Hit("z", "Big personality", "seen")]
        row = S.summarize("TIPI", hits, {"seen"}, set(), 1, NAMES["TIPI"])
        self.assertEqual((row["new"], row["on_target"], row["attachments"]), (4, "50%", 1))
        self.assertEqual(set(row), set(S.FIELDNAMES))

    def test_no_share_for_a_term_that_is_not_an_instrument(self):
        row = S.summarize("generative AI", [Hit("z", "AI", "u")], set(), set(), 1)
        self.assertEqual(row["on_target"], "")


if __name__ == "__main__":
    unittest.main()
