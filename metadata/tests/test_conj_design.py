"""The conjoint design records (data/conjoint/design_tables.csv, design_outcomes.csv),
the attribute crosswalk (data/conjoint/crosswalk.csv), the attribute concepts
(data/conjoint/attribute_concepts.csv) and the topic tags (data/conjoint/tags.csv).

Offline. Checks the codes each column may hold, that keys are unique, and that
every table the ledger (data/conjoint/candidates.csv) marks built or uploaded
has a design row. Whether every outcome COLUMN of a live table has an outcome
row needs the table schema, so 16_conjoint.R reports that when it runs.

Run: python metadata/tests/test_conj_design.py -v
"""
import csv
import re
import unittest
from pathlib import Path

CONJ = Path(__file__).resolve().parents[2] / "data" / "conjoint"

TABLE_COLS = ["table", "country", "display_language", "label_language", "restrictions",
              "level_weights", "restrictions_note", "attr_order", "survey_weight", "presentation",
              "task_source", "profile_source", "repeat_source", "evidence"]
TAG_COLS = ["table", "domain", "choice_object", "rater", "note"]
#: data/conjoint/README.md, "Topic tags". Add a value there and here together.
DOMAINS = {"candidate_choice", "immigration_asylum", "climate_energy_environment",
           "international_economy", "democracy_institutions", "foreign_policy_security",
           "health_covid", "tax_welfare_economy", "consumer_products",
           "social_identity_interpersonal", "labour_hiring", "crime_justice_policing",
           "technology_ai_privacy", "political_communication", "parties_platforms",
           "public_administration", "corruption_accountability", "housing_neighbourhoods",
           "other"}
CHOICE_OBJECTS = {"person", "policy", "scenario", "product_service", "place", "organisation",
                  "message"}
OUTCOME_COLS = ["table", "outcome", "type", "question", "opt_out", "scale_min", "scale_max",
                "low_anchor", "high_anchor", "rescaled_from", "linked_to", "evidence"]
SOURCE = {"recorded", "inferred", "unknown"}
#: README "Design records": where a repeated task's levels and positions come from.
REPEAT_SOURCE = {"none", "recorded", "copied", "inferred_from_answers", "unknown"}
ISO_LIST = re.compile(r"^(unknown|[a-z]{2,3}(;[a-z]{2,3})*)$")
COUNTRY_LIST = re.compile(r"^(unknown|[A-Z]{2}(;[A-Z]{2})*)$")
NAME = re.compile(r"^[a-z0-9_]+")


def read(name):
    with open(CONJ / name, newline="", encoding="utf-8") as f:
        r = csv.DictReader(f)
        return r.fieldnames, list(r)


def ledger_tables():
    """Tables the ledger marks built or uploaded. A cell can carry a note after the
    name ("shandler_2023_cyberterror (replaces _us/_uk/_il)"); the name is the
    leading token."""
    _, rows = read("candidates.csv")
    out = set()
    for r in rows:
        if r["status"] in ("built", "uploaded"):
            for piece in r["tables"].split(";"):
                m = NAME.match(piece.strip())
                if m:
                    out.add(m.group(0))
    return out


class TablesFile(unittest.TestCase):
    def setUp(self):
        self.cols, self.rows = read("design_tables.csv")

    def test_columns(self):
        self.assertEqual(self.cols, TABLE_COLS)

    def test_unique(self):
        names = [r["table"] for r in self.rows]
        self.assertEqual(len(names), len(set(names)))

    def test_codes(self):
        for r in self.rows:
            t = r["table"]
            self.assertRegex(r["country"], COUNTRY_LIST, t)
            self.assertRegex(r["display_language"], ISO_LIST, t)
            self.assertRegex(r["label_language"], ISO_LIST, t)
            self.assertIn(r["restrictions"], {"none", "yes", "observed", "unknown"}, t)
            self.assertIn(r["level_weights"], {"uniform", "nonuniform", "observed", "unknown"}, t)
            needs = r["restrictions"] in ("yes", "observed") or r["level_weights"] == "nonuniform"
            if needs:   # a note may also explain a none/unknown/uniform value
                self.assertTrue(r["restrictions_note"], f"{t}: restrictions_note gives the rule or the weights")
            self.assertIn(r["attr_order"], {"fixed", "respondent", "task", "unknown"}, t)
            self.assertIn(r["survey_weight"], {"kept", "none", "not_kept", "unknown"}, t)
            self.assertIn(r["presentation"], {"grid", "text", "image", "unknown"}, t)
            self.assertIn(r["task_source"], SOURCE, t)
            self.assertIn(r["profile_source"], SOURCE, t)
            self.assertIn(r["repeat_source"], REPEAT_SOURCE, t)

    def test_ledger_covered(self):
        missing = ledger_tables() - {r["table"] for r in self.rows}
        self.assertFalse(missing, f"built/uploaded tables with no design row: {sorted(missing)}")


class OutcomesFile(unittest.TestCase):
    def setUp(self):
        self.cols, self.rows = read("design_outcomes.csv")
        _, tabs = read("design_tables.csv")
        self.tables = {r["table"] for r in tabs}

    def test_columns(self):
        self.assertEqual(self.cols, OUTCOME_COLS)

    def test_unique(self):
        keys = [(r["table"], r["outcome"]) for r in self.rows]
        self.assertEqual(len(keys), len(set(keys)))

    def test_every_table_has_outcomes(self):
        self.assertEqual({r["table"] for r in self.rows}, self.tables)

    def test_codes(self):
        for r in self.rows:
            k = f'{r["table"]}:{r["outcome"]}'
            self.assertRegex(r["outcome"], r"^(choice|rating)(_[a-z0-9_]+)?$", k)
            self.assertEqual(r["type"], r["outcome"].split("_")[0], k)
            self.assertTrue(r["question"], k)
            if r["type"] == "choice":
                self.assertIn(r["opt_out"], {"yes", "no", "unknown"}, k)
                for c in ("scale_min", "scale_max", "low_anchor", "high_anchor", "rescaled_from"):
                    self.assertEqual(r[c], "", f"{k}: {c} is for ratings")
            else:
                self.assertEqual(r["opt_out"], "", k)
                lo, hi = float(r["scale_min"]), float(r["scale_max"])
                self.assertLess(lo, hi, k)
                self.assertTrue(r["low_anchor"] and r["high_anchor"], k)

    def test_linked_to(self):
        """linked_to names another outcome of the same table, and the link is recorded both ways."""
        have = {(r["table"], r["outcome"]): r["linked_to"] for r in self.rows}
        for (t, o), v in have.items():
            if not v:
                continue
            k = f"{t}:{o}"
            for w in v.split(";"):
                self.assertNotEqual(w, o, k)
                self.assertIn((t, w), have, f"{k}: linked_to {w} is not an outcome of the table")
                self.assertIn(o, have[(t, w)].split(";"), f"{k}: {t}:{w} does not link back")


class TagsFile(unittest.TestCase):
    def setUp(self):
        self.cols, self.rows = read("tags.csv")
        _, tabs = read("design_tables.csv")
        self.tables = {r["table"] for r in tabs}

    def test_columns(self):
        self.assertEqual(self.cols, TAG_COLS)

    def test_unique(self):
        names = [r["table"] for r in self.rows]
        self.assertEqual(len(names), len(set(names)))

    def test_codes(self):
        for r in self.rows:
            t = r["table"]
            domains = r["domain"].split(";")
            self.assertTrue(all(d in DOMAINS for d in domains), f"{t}: domain {r['domain']}")
            self.assertEqual(len(domains), len(set(domains)), t)
            self.assertIn(r["choice_object"], CHOICE_OBJECTS, t)
            self.assertTrue(r["rater"], t)

    def test_every_design_table_tagged(self):
        missing = self.tables - {r["table"] for r in self.rows}
        self.assertFalse(missing, f"design tables with no topic tags: {sorted(missing)}")


#: concept -> the harmonized values it may take: a set, or a test a value must pass.
#: A new concept is added here with its values, and documented in data/conjoint/README.md.
YEARS = re.compile(r"^\d{1,3}(\.5)?$")
CONCEPTS = {"profile_gender": {"female", "male"},
            "profile_age": lambda v: bool(YEARS.match(v)) and 18 <= float(v) <= 110}
#: data/conjoint/README.md, "Attribute concepts": which attribute of a table carries an idea,
#: without harmonizing its levels. Gender is in crosswalk.csv instead.
ATTRIBUTE_CONCEPTS = {"profile_age", "profile_party", "profile_ideology", "profile_experience",
                      "profile_race_ethnicity", "profile_education", "profile_occupation",
                      "profile_religion", "profile_family"}
CROSSWALK_COLS = ["concept", "table", "attribute", "level", "value", "signal", "evidence"]


class CrosswalkExemptFile(unittest.TestCase):
    """Gender-named attributes that are deliberately not mapped, each with a reason."""
    def test_rows(self):
        cols, rows = read("crosswalk_exempt.csv")
        self.assertEqual(cols, ["table", "attribute", "reason"])
        _, xw = read("crosswalk.csv")
        mapped = {(r["table"], r["attribute"]) for r in xw}
        _, tabs = read("design_tables.csv")
        tables = {r["table"] for r in tabs}
        keys = [(r["table"], r["attribute"]) for r in rows]
        self.assertEqual(len(keys), len(set(keys)))
        for r in rows:
            k = (r["table"], r["attribute"])
            self.assertTrue(r["reason"].strip(), k)
            self.assertTrue(r["attribute"].startswith("attr_"), k)
            self.assertIn(r["table"], tables, k)
            self.assertNotIn(k, mapped, f"{k} is both mapped and exempt")


class CrosswalkFile(unittest.TestCase):
    def setUp(self):
        self.cols, self.rows = read("crosswalk.csv")
        _, tabs = read("design_tables.csv")
        self.tables = {r["table"] for r in tabs}

    def test_columns(self):
        self.assertEqual(self.cols, CROSSWALK_COLS)

    def test_unique(self):
        keys = [(r["concept"], r["table"], r["attribute"], r["level"]) for r in self.rows]
        self.assertEqual(len(keys), len(set(keys)))

    def test_codes(self):
        for r in self.rows:
            k = f'{r["concept"]}:{r["table"]}:{r["attribute"]}:{r["level"]}'
            self.assertIn(r["concept"], CONCEPTS, k)
            ok = CONCEPTS[r["concept"]]
            self.assertTrue(ok(r["value"]) if callable(ok) else r["value"] in ok, f'{k}: value {r["value"]}')
            self.assertIn(r["signal"], {"explicit", "name", "photo"}, k)
            self.assertTrue(r["attribute"].startswith("attr_"), k)
            # attr_<name>_code holds codes with no displayed text (#3474): nothing to map
            self.assertFalse(r["attribute"].endswith("_code"), f"{k}: a _code attribute is not crosswalked")
            self.assertTrue(r["level"] and r["evidence"], k)
            self.assertIn(r["table"], self.tables, f"{k}: table has no design record")

    def test_one_attribute_per_table_and_concept(self):
        seen = {}
        for r in self.rows:
            seen.setdefault((r["concept"], r["table"]), set()).add(r["attribute"])
        many = {k: v for k, v in seen.items() if len(v) > 1}
        self.assertFalse(many, "a concept maps to one attribute per table")

    def test_contrast_exists(self):
        """A table where every level maps to one value has no contrast to estimate."""
        vals = {}
        for r in self.rows:
            vals.setdefault((r["concept"], r["table"]), set()).add(r["value"])
        flat = sorted(k for k, v in vals.items() if len(v) < 2)
        self.assertFalse(flat, f"no contrast: {flat}")


class AttributeConceptsFile(unittest.TestCase):
    def setUp(self):
        self.cols, self.rows = read("attribute_concepts.csv")
        _, tabs = read("design_tables.csv")
        self.tables = {r["table"] for r in tabs}

    def test_columns(self):
        self.assertEqual(self.cols, ["concept", "table", "attribute", "evidence"])

    def test_rows(self):
        keys = [(r["concept"], r["table"], r["attribute"]) for r in self.rows]
        self.assertEqual(len(keys), len(set(keys)))
        for r in self.rows:
            k = f'{r["concept"]}:{r["table"]}:{r["attribute"]}'
            self.assertIn(r["concept"], ATTRIBUTE_CONCEPTS, k)
            self.assertTrue(r["attribute"].startswith("attr_"), k)
            self.assertFalse(r["attribute"].endswith("_code"), f"{k}: codes carry no displayed text")
            self.assertTrue(r["evidence"].strip(), k)
            self.assertIn(r["table"], self.tables, f"{k}: table has no design record")

    def test_crosswalk_agrees(self):
        """An attribute harmonized in crosswalk.csv carries the same concept here."""
        _, xw = read("crosswalk.csv")
        tagged = {(r["concept"], r["table"], r["attribute"]) for r in self.rows}
        for r in xw:
            if r["concept"] in ATTRIBUTE_CONCEPTS:
                k = (r["concept"], r["table"], r["attribute"])
                self.assertIn(k, tagged, f"{k} is in crosswalk.csv but not attribute_concepts.csv")


if __name__ == "__main__":
    unittest.main()
