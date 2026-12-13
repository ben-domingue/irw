"""data/conjoint/add_optout.py: the opt-out flag added to built conjoint tables (#3681).

Offline. Run: python metadata/tests/test_conj_optout.py -v
"""
import csv
import importlib.util
import unittest
from pathlib import Path

CONJ = Path(__file__).resolve().parents[2] / "data" / "conjoint"
_spec = importlib.util.spec_from_file_location("add_optout", CONJ / "add_optout.py")
add_optout = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(add_optout)

HEADER = ["id", "task", "profile", "choice", "attr_a", "trial_arm", "cov_x"]


def rows(choices):
    """One respondent; `choices` is a list of per-task answers, e.g. ["1", "0"]."""
    return [["1", str(t), str(p), c, "x", "a", "None"]
            for t, task in enumerate(choices, 1) for p, c in enumerate(task, 1)]


class AddOptoutTest(unittest.TestCase):
    def test_flag_per_task(self):
        h, r, added = add_optout.add_flags(HEADER, rows([["1", "0"], ["0", "0"], ["", ""]]), ["choice"])
        self.assertEqual(added, ["trial_optout"])
        self.assertEqual(h, HEADER[:6] + ["trial_optout", "cov_x"])
        self.assertEqual([x[6] for x in r], ["0", "0", "1", "1", "", ""])
        self.assertEqual({x[7] for x in r}, {"None"})       # other cells untouched

    def test_named_choice(self):
        h = [c.replace("choice", "choice_vote") for c in HEADER]
        self.assertEqual(add_optout.add_flags(h, rows([["1", "0"]]), ["choice_vote"])[2], ["trial_optout_vote"])

    def test_single_profile_tables_get_no_flag(self):
        self.assertEqual(add_optout.add_flags(HEADER, rows([["1"], ["0"]]), ["choice"])[2], [])

    def test_bad_tasks_are_refused(self):
        for task in (["1", ""], ["1", "1"]):
            with self.assertRaises(ValueError):
                add_optout.add_flags(HEADER, rows([task]), ["choice"])

    def test_not_stated_tables_are_opt_out_designs(self):
        with open(CONJ / "design_outcomes.csv", newline="", encoding="utf-8") as f:
            yes = {r["table"] for r in csv.DictReader(f) if r["opt_out"] == "yes"}
        self.assertLessEqual(set(add_optout.NOT_STATED), yes)


if __name__ == "__main__":
    unittest.main()
