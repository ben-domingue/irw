#!/usr/bin/env python3
# Source: https://zenodo.org/records/16934152
# DOI: 10.5281/zenodo.16934152 (data)
#   Kilav-Levin R, Gouzman Allouche M, Danino E (2025). Navigating Synchronous Spaces in the Flipped Classroom
#     Dataset [Data set]. Zenodo. https://doi.org/10.5281/zenodo.16934152
# License: CC BY 4.0 (Zenodo record metadata)
# Data: the record's one workbook (sheet "relevant"): 250 Israeli college students in four cohorts (group: OFEK,
#   mivchar, shaare, tal) taking a flipped-classroom anatomy course whose synchronous sessions ran face to face or on
#   Zoom. Headers are Hebrew/English; no README.
# Tables:
#   _final (q1-q17, the course exam). The file codes 1 = correct, 2 = incorrect, 0 = not counted: with that reading
#     the deposit's own "partial grade" (= correct / (correct + incorrect)) is reproduced for all 250 rows. Shipped
#     as 1/0, 0 cells dropped.
#   _session_rating (12 items, 1-5): six statements about the Zoom Q&A sessions (zoom_1-6: teaching was clear, sessions
#     helped understanding, Zoom convenient, Zoom efficient, learning in Q&A sessions suited me, would like more such
#     courses) and six about the classroom sessions (class_1-6, the same statements with in-class versions of 3-4).
# Not carried: the 17-item retest (q1.1-q17.1, 123 students, 1/2): its share of 1s matches the deposit's
#   "memory grade" for 117 of 123, so its coding is not established either; the six weekly quizzes (Date_k, topic items, grade_k): with the same 1/2/0 reading their grades are
#   reproduced in only 85-99% of rows per quiz, so the coding is not established; every grade/percentage column; the
#   number of children and the empty special-needs column; prior-education, work and study-habit questions.
# id: the deposit's row number.
# Covariates: cov_group (cohort), cov_marital_status, cov_religious_affiliation, cov_birth_country, cov_region
#   (Hebrew values translated).
# Screens: no whole-row duplicates (0, pinned). PII: none.
# Item text: not shipped -- the final and retest questions are not in the deposit; the rating headers are short
#   Hebrew labels, paraphrased above.
import io
import sys
from pathlib import Path

import pandas as pd
import requests

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))
from irw_validate._checks import run_qc  # noqa: E402

OUT = REPO_ROOT / "automated_finding" / "irw_output"
OUT.mkdir(parents=True, exist_ok=True)
URL = "https://zenodo.org/api/records/16934152/files/DataSet%20Navigating%20Synchronous%20Spaces.xlsx/content"
N_ROWS = 250
EXPECTED_DUP_ROWS = 0

RATING = ['הוראה במפגשי שו"ת ברורה', 'מפגשי שו"ת עזרו להבנה', 'זום נוח', 'זום יעל', 'למידה במפגשי שו"ת מתאים',
          'אשמח לקורסים נוספים', 'הוראה במפגשי שו"ת ברורה.1', 'מפגשי שו"ת עזרו להבנה.1', 'למידה  בכיתה',
          'בכיתה יעל', 'למידה במפגשי שו"ת מתאים.1', 'אשמח לקורסים נוספים.1']
RATING_CODES = [f"zoom_{i}" for i in range(1, 7)] + [f"class_{i}" for i in range(1, 7)]
COVS = {
    "group": ("cov_group", {"OFEK": "ofek", "mivchar": "mivchar", "shaare": "shaare", "tal": "tal"}),
    "מצב משפחתי": ("cov_marital_status", {"רווקה": "single", "נשואה": "married", "גרושה": "divorced"}),
    "שייכות דתית": ("cov_religious_affiliation", {"דתיה": "religious", "חרדית": "haredi", "מסורתית": "traditional"}),
    "ארץ לידה": ("cov_birth_country", {"ישראל": "israel", "אחר": "other"}),
    "אזור מגורים": ("cov_region", {"ירושלים והסביבה": "jerusalem_area", "מרכז": "center", "דרום": "south",
                                   "צפון": "north"}),
}


def main():
    r = requests.get(URL, timeout=300, headers={"User-Agent": "irw-pipeline/1.0"})
    r.raise_for_status()
    d = pd.read_excel(io.BytesIO(r.content))
    assert len(d) == N_ROWS and d["number"].is_unique, len(d)
    assert int(d.drop(columns=["number"]).duplicated().sum()) == EXPECTED_DUP_ROWS
    d = d.copy()
    d["id"] = d["number"].astype(int)
    covs = []
    for src, (cov, mp) in COVS.items():
        v = d[src].astype("string").str.strip()
        d[cov] = v.map(mp).astype(object)
        assert d[cov].notna().sum() == v.notna().sum(), (cov, set(v.dropna()) - set(mp))
        covs.append(cov)

    fin = [f"q{i}" for i in range(1, 18)]
    X = d[fin]
    share = (X == 1).sum(axis=1) / ((X == 1) | (X == 2)).sum(axis=1) * 100
    assert ((share - d["partial grade"]).abs() < 0.01).all(), "final coding not reproduced"
    wide = {
        "kilavlevin_2025_final": d[fin].replace({0: pd.NA, 1: 1, 2: 0}).set_axis([f"q{i}" for i in range(1, 18)], axis=1),
        "kilavlevin_2025_session_rating": d[RATING].set_axis(RATING_CODES, axis=1),
    }
    ranges = {"kilavlevin_2025_final": (0, 1),
              "kilavlevin_2025_session_rating": (1, 5)}
    total = 0
    for name, w in wide.items():
        lo, hi = ranges[name]
        t = pd.concat([d[["id"] + covs], w], axis=1).melt(id_vars=["id"] + covs, var_name="item", value_name="resp")
        t = t.dropna(subset=["resp"])
        t["resp"] = pd.to_numeric(t["resp"])
        assert t["resp"].between(lo, hi).all() and (t["resp"] % 1 == 0).all(), (name, sorted(t.resp.unique()))
        t["resp"] = t["resp"].astype(int)
        t = t[["id", "item", "resp"] + covs].sort_values(["id", "item"])
        fails = [c for c in run_qc(t, permitted_values=range(lo, hi + 1)) if c.status == "fail"]
        assert not fails, (name, fails)
        t.to_csv(OUT / f"{name}.csv", index=False)
        total += len(t)
        print(name, len(t), t.id.nunique(), t.item.nunique())
    print("total responses", total)


if __name__ == "__main__":
    main()
