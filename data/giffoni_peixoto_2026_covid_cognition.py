#!/usr/bin/env python3
# Source: https://doi.org/10.5281/zenodo.24114044 ("Executive Function in Older
#   Adults after COVID-19", Giffoni M. N. P. Peixoto & Almondes, Zenodo, 2026).
# Licence: CC BY 4.0 (Zenodo record, checked 2026-12-23).
# Data: COVID_Cognition_2021-2023.xlsx, sheets ANP_A1, ANP_A2, ANP_A3: the
#   neuropsychological battery at three assessments of adults aged 60-80 in
#   Brazil, with and without a history of SARS-CoV-2 infection at enrolment
#   (192, 174 and 161 people; everyone at assessments 2 and 3 is in assessment 1).
#   The Med_A* sheets (medical history, medication, sleep, mood questionnaires)
#   are not read.
#
# Count tables for the `count` collection (irw#4079):
#
#   giffoni_peixoto_2026_verbal_fluency  Four verbal fluency tasks: animals and
#       the letters F, A and S. resp = number of words produced. NO exposure
#       column: the record does not state the time allowed per task, and
#       datastandard.md forbids filling in the usual one.
#   giffoni_peixoto_2026_ravlt  Rey Auditory Verbal Learning Test, words recalled
#       per trial: learning trials A1-A5, interference list B1, recall after
#       interference A6 and delayed recall A7. exposure_n = 15, the length of the
#       RAVLT word lists. The record does not print the list length; 15 is the
#       instrument's definition and the largest value in every trial column is at
#       most 15 (asserted). Assessment 1 carries A6 and A7 only: the sheet has no
#       trial columns for A1-A5 and B1 there, just their sum.
#
# wave = assessment number (1, 2, 3). id = the workbook's participant number.
# Covariates, all from assessment 1: cov_age (age at enrolment; the later sheets
#   repeat it), cov_sex (female/male), cov_education_years (11, 16 or 18 as
#   stored), cov_covid (1 = history of SARS-CoV-2 infection at enrolment, 0 =
#   comparison group). Later sheets also record comparison-group members who were
#   infected during follow-up ("1N2C3C" and the like); that is not shipped.
# Not shipped:
#   - FAS, RAVLT sum A1-A5, RAVLT REC, the z-score: composites or derived scores.
#     The stored sum A1-A5 also exceeds its possible maximum of 75 in assessments
#     2 and 3 (up to 114), so it is not usable as a check on the trials.
#   - Five Digit Test times (measured quantities) and error counts. The error
#     columns run 0-39 at assessment 1 but 0-16 and 0-13 later, with the first two
#     conditions at 0-25 against 0-1 and 0-2; they look like a different quantity
#     at assessment 1 and are held out until the authors' paper settles it.
#   - Sticks, FAB and BPA scores: test totals, not counts per item, and BPA
#     carries 999 sentinels.
# Item text: none. The items are task names.

import os
import sys
from pathlib import Path

import pandas as pd
import requests

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))
import irw_validate  # noqa: E402
from irw_validate._checks import run_qc  # noqa: E402

OUT_DIR = REPO_ROOT / "automated_finding" / "irw_output"
RAW_DIR = Path(os.environ.get("IRW_RAW_DIR",
                              REPO_ROOT / "automated_finding" / "runs" / "raw")) / "zenodo_24114044"
UA = {"User-Agent": "IRW-Finder/1.0"}
URL = ("https://zenodo.org/api/records/24114044/files/"
       "COVID_Cognition_2021-2023.xlsx/content")
P = "giffoni_peixoto_2026_"
SHEETS = {"ANP_A1": (1, 192), "ANP_A2": (2, 174), "ANP_A3": (3, 161)}
VF = {"Animal verbal fluency": "vf_animals", "F": "vf_letter_f", "A": "vf_letter_a",
      "S": "vf_letter_s"}
RAVLT = {f"RAVLT {t}": f"ravlt_{t.lower()}"
         for t in ("A1", "A2", "A3", "A4", "A5", "B1", "A6", "A7")}
RAVLT_WORDS = 15
COVS = ["cov_age", "cov_sex", "cov_education_years", "cov_covid"]


def fetch() -> Path:
    p = RAW_DIR / "COVID_Cognition_2021-2023.xlsx"
    if not p.exists():
        RAW_DIR.mkdir(parents=True, exist_ok=True)
        r = requests.get(URL, headers=UA, timeout=300)
        r.raise_for_status()
        p.write_bytes(r.content)
    return p


def emit(tables: dict) -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    for name, t in tables.items():
        assert len(name) <= 40 and not t.duplicated(["id", "item", "wave"]).any()
        assert t["id"].nunique() >= 100
        fails = [(c.name, c.detail) for c in run_qc(t) if c.status == "fail"]
        assert not fails, (name, fails)
        report = irw_validate.validate_frame(t, label=name, profile="upload")
        assert report.conforms and not report.errors, \
            (name, [(f.check, f.message) for f in report.errors])
        for f in report.warnings:
            print(f"    [validate warn] {name} {f.check}: {f.message[:160]}")
        t.to_csv(OUT_DIR / f"{name}.csv", index=False)
        print(f"{name}.csv: rows={len(t)} ids={t['id'].nunique()} "
              f"items={t['item'].nunique()} resp={t['resp'].min():g}-{t['resp'].max():g} "
              f"waves={sorted(t['wave'].unique())}")


def main() -> None:
    book = pd.ExcelFile(fetch())
    sheets = {}
    for name, (wave, n) in SHEETS.items():
        d = book.parse(name)
        assert len(d) == n and d["Nº"].is_unique and d["Nº"].notna().all(), name
        d["id"] = d["Nº"].astype(int)
        sheets[wave] = d
    base = sheets[1]
    assert all(set(sheets[w]["id"]) <= set(base["id"]) for w in (2, 3))
    assert set(base["Sex"]) == {"Female", "Male"}
    assert set(base["COVID STATUS"]) == {"Yes", "No"}
    cov = pd.DataFrame({
        "id": base["id"],
        "cov_age": base["Age"].astype(int),
        "cov_sex": base["Sex"].str.lower(),
        "cov_education_years": base["Years of education"].astype(int),
        "cov_covid": (base["COVID STATUS"] == "Yes").astype(int),
    })
    assert cov["cov_age"].between(60, 80).all()

    def long(items: dict) -> pd.DataFrame:
        parts = []
        for wave, d in sheets.items():
            have = [c for c in items if c in d.columns]
            t = d.melt(id_vars="id", value_vars=have, var_name="item",
                       value_name="resp").dropna(subset=["resp"])
            t["wave"] = wave
            parts.append(t)
        t = pd.concat(parts, ignore_index=True)
        assert (t["resp"] % 1 == 0).all() and (t["resp"] >= 0).all()
        t["resp"] = t["resp"].astype(int)
        t["item"] = t["item"].map(items)
        return t.merge(cov, on="id", how="left", validate="m:1")

    vf = long(VF)
    assert vf["resp"].max() < 100                       # no 999 sentinel
    assert len(vf) == 4 * (192 + 174 + 161)
    vf = vf[["id", "item", "resp", "wave"] + COVS]

    rv = long(RAVLT)
    assert rv["resp"].max() <= RAVLT_WORDS
    assert set(rv.loc[rv["wave"] == 1, "item"]) == {"ravlt_a6", "ravlt_a7"}
    assert len(rv) == 2 * 192 + 8 * (174 + 161)
    rv["exposure_n"] = RAVLT_WORDS
    rv = rv[["id", "item", "resp", "wave", "exposure_n"] + COVS]

    key = ["id", "wave", "item"]
    emit({
        P + "verbal_fluency": vf.sort_values(key).reset_index(drop=True),
        P + "ravlt": rv.sort_values(key).reset_index(drop=True),
    })


if __name__ == "__main__":
    main()
