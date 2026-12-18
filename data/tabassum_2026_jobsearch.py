#!/usr/bin/env python3
# Source: https://zenodo.org/records/25130265
# DOI: 10.5281/zenodo.25130265
# Data: "Research Survey_ Job Search Experience & Mental Well-being of
#   University Students in Bangladesh (Responses) - Form Responses 1 (2).csv"
#   (206 rows x 53 columns, a Google Forms export), with the depositor's
#   Survey_Data_Audit.md and Dataset_Description.docx, same deposit.
# License: CC BY 4.0 (Zenodo record metadata).
# Tabassum, N. (2026). Bangladesh Job Search and Mental Well-Being Survey.
#   Undergraduate thesis data, Daffodil International University; final-year
#   students and recent graduates, bilingual Bangla-English form, submissions
#   26 September - 13 November 2026.
#
# Found by the repos monthly of 2026-12-16 (BATCH_LOG 2026-12-16g), `good`.
#
# THREE OUTPUT TABLES, 204 consenting respondents (the 2 who declined at A1
# have no answers and are dropped):
#   tabassum_2026_mspss  D1-D12, 1-7. English stems are the Multidimensional
#     Scale of Perceived Social Support (Zimet et al. 1988) verbatim and in its
#     order (the depositor's audit says the same). The export stores the
#     number only, so the anchors as displayed are not known.
#   tabassum_2026_phq9   E1-E9, 0-3, from "0 = Not at all" ... "3 = Nearly
#     every day" labels in the cells.
#   tabassum_2026_gad7   F1-F7, 0-3, same label format.
# Item codes are the form's own question numbers (the "D1." prefix of each
# header), not positions.
#
# NOT SHIPPED: B8 and C1-C14 (job-search single items and bands, not a scale;
# the depositor's audit advises against combining them), A1 (consent), the
# timestamp.
#
# Covariates: B1-B7 as their English category labels (gender, age band,
#   university type, discipline, CGPA band, graduation status, household
#   income band), and cov_attention_check_pass from G1, which asks for
#   "4 = Somewhat Agree": 141 of 204 pass. Failing rows are kept and flagged,
#   not dropped; no exclusion rule was published.
#
# Integrity: no duplicate rows, no duplicate answer profiles ignoring the
#   timestamp (checked here and in the depositor's audit). Identical answers
#   across a whole block: D 24, E 38, F 64 of 204 respondents.
#
# Item text: SHIPPED for all three, English wording from the column headers
#   (the form displayed English and Bangla together). Rights: PHQ-9 and GAD-7
#   register `ship` (PHQ family, no permission required); MSPSS register `ship`
#   (free to use, attribution). The Bangla wording on the form is not shipped.
#
# PII: no names, emails, phone numbers, student IDs or institutions; every
#   non-item column is a category band. The timestamp is not carried.

import os
import re
import sys

import pandas as pd

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO_ROOT)
from irw_validate._checks import run_qc  # noqa: E402

OUT_DIR = os.path.join(REPO_ROOT, "automated_finding", "irw_output")
TEXT_DIR = os.path.join(REPO_ROOT, "automated_finding", "itemtext_output")
INSTRUMENT = {
    "D": "Multidimensional Scale of Perceived Social Support (MSPSS), Zimet, "
         "Dahlem, Zimet & Farley (1988)",
    "E": "Patient Health Questionnaire-9 (PHQ-9), Kroenke, Spitzer & Williams "
         "(2001)",
    "F": "Generalized Anxiety Disorder-7 (GAD-7), Spitzer, Kroenke, Williams & "
         "Lowe (2006)"}
RAW = os.environ.get("TABASSUM_RAW", "Form Responses 1 (2).csv")

COVS = {"B1": "cov_gender", "B2": "cov_age_band", "B3": "cov_university_type",
        "B4": "cov_discipline", "B5": "cov_cgpa_band",
        "B6": "cov_graduation_status", "B7": "cov_household_income_band"}
TABLES = {"D": ("tabassum_2026_mspss", 12, 1, 7),
          "E": ("tabassum_2026_phq9", 9, 0, 3),
          "F": ("tabassum_2026_gad7", 7, 0, 3)}
SKIP = {"Timestamp", "A1", "B8", "G1"} | {f"C{i}" for i in range(1, 15)}


def english(label):
    """'Male (পুরুষ)' -> 'Male'; drop a trailing Bangla parenthetical."""
    s = str(label).strip()
    return re.sub(r"\s*\([^()]*[ঀ-৿][^()]*\)\s*$", "", s).strip()


def code_of(col):
    m = re.match(r"([A-G]\d+)\.", col)
    return m.group(1) if m else col


def write_itemtext(k, table, cols, headers, raw, lo, hi):
    """English stem = first line of the header after the "D1. " number.
    Options: PHQ/GAD cells carry "0 = Not at all (Bangla)", so the English
    label is read off the cells; the MSPSS export stores numbers only, so its
    option_text is left blank rather than supplied from the published form."""
    rows = []
    for c in cols:
        stem = headers[c].split("\n")[0]
        stem = re.sub(r"^[A-G]\d+\.\s*", "", stem).strip()
        labels = {}
        if k != "D":
            for v in raw[c].dropna().unique():
                m = re.match(r"^(\d)\s*=\s*(.*)$", v)
                labels[int(m.group(1))] = english(m.group(2))
        for r in range(lo, hi + 1):
            rows.append({"table": table, "section_id": f"{table}_1",
                         "subscale": None, "item": c,
                         "instrument": INSTRUMENT[k], "instructions": None,
                         "section_prompt": None, "item_text": stem,
                         "correct_response": None,
                         "option_text": labels.get(r), "resp": r})
    out = pd.DataFrame(rows)
    out.to_csv(os.path.join(TEXT_DIR, f"{table}__items.csv"), index=False,
               quoting=1, na_rep="NA")


def main():
    d = pd.read_csv(RAW)
    assert d.shape == (206, 53), d.shape
    headers = {code_of(c): c for c in d.columns}
    d.columns = [code_of(c) for c in d.columns]
    assert d.columns.is_unique
    d = d[d["A1"].str.contains("Yes, I consent", na=False)].copy()
    assert len(d) == 204
    items = {k: [f"{k}{i}" for i in range(1, v[1] + 1)] for k, v in TABLES.items()}
    accounted = set(COVS) | SKIP | {c for v in items.values() for c in v}
    assert accounted == set(d.columns), set(d.columns) ^ accounted
    assert not d.drop(columns="Timestamp").duplicated().any()

    d.insert(0, "id", range(1, len(d) + 1))
    for b, cov in COVS.items():
        d[cov] = d[b].map(english).str.replace("\u09f3", "BDT ", regex=False)
    d["cov_attention_check_pass"] = d["G1"].str.startswith("4 =").astype(int)
    print("attention pass:", d["cov_attention_check_pass"].sum())
    covs = list(COVS.values()) + ["cov_attention_check_pass"]

    raw = d.copy()
    for k, (table, n, lo, hi) in TABLES.items():
        cols = items[k]
        for c in cols:
            if k == "D":
                d[c] = d[c].astype(float).astype(int)
            else:
                d[c] = d[c].str.extract(r"^(\d)\s*=")[0].astype(int)
        out = d.melt(id_vars=["id"] + covs, value_vars=cols,
                     var_name="item", value_name="resp")
        assert out["resp"].between(lo, hi).all()
        out = out[["id", "item", "resp"] + covs]
        res = run_qc(out, permitted_values=list(range(lo, hi + 1)))
        print(table, out.shape, out["id"].nunique(), "ids")
        for c in res:
            if c.status != "pass":
                print("  QC", c.status, c.name, c.detail[:200])
        assert not [c for c in res if c.status == "fail"]
        out.to_csv(os.path.join(OUT_DIR, f"{table}.csv"), index=False)
        write_itemtext(k, table, cols, headers, raw, lo, hi)


if __name__ == "__main__":
    main()
