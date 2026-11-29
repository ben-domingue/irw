#!/usr/bin/env python3
# Source: https://data.mendeley.com/datasets/47jrp8w56h
# DOI: 10.17632/47jrp8w56h (data)
#   Maier T (2022). Survey on product safety culture in regulated product development (survey data) [Data set].
#     Mendeley Data. https://doi.org/10.17632/47jrp8w56h
#   Article (per the record and its appendix): Maier T. Product safety culture as a concept for the development of
#     safety-critical products in regulated industries. Safety Science.
# License: CC BY 4.0 (Mendeley Data record)
# Data: "2021-11-02 Survey raw and imputed (english).xlsx" (version 4), sheet "Rawdata (valid-only)": 126 engineers and
#   managers in regulated product development (automotive, medical devices, rail, other), June 2021, 55 agreement
#   statements on six pages (Q1-Q6 = pages A-F), 1-5; -1 = no answer (dropped).
# Item labels: the record's Product_Safety_Culture_APPENDIX.pdf, Table A1, labels every statement Cat-<page><position>
#   with its PSC-model category and an inverse-scale flag. Pages A-E carry the nine categories in one order (Saf, Eth,
#   Eco, Und, Com, Tru, Reg, Who, Cmt); page F has ten (Saf, Cmt, Eth, Eco, Und, Com, Tru, Reg, Who, Cmt). Checked
#   against the workbook's own SPSS sheet (124 shared respondents, coded by label): all 52 labels present there agree
#   cell for cell, either equal or, for the 19 Table A1 marks inverse, exactly 6 - x. So the raw sheet is unreversed and
#   is what ships. Eco-E3, Reg-C7 and Reg-F8 (dropped by the author for missingness) are kept.
# Tables, item = the appendix label, one per category: _safety_systems (Saf, 6), _ethics (Eth, 6), _external (Eco, 6),
#   _understanding (Und, 6), _communication (Com, 6), _trust (Tru, 6), _regulation (Reg, 6), _holism (Who, 6),
#   _commitment (Cmt, 7).
# id: the deposit's "ID New".
# Covariates: cov_industry (Q7; the German "Medizintechnik" merged into medical_devices), cov_experience_years (Q8
#   bands), cov_age_group (Q9), cov_country (Q23), cov_language (survey language).
# Not carried: the original ID, dates and durations, function/area checklists (Q10-Q11), safety-class questions
#   (Q12-Q17), free-text product and "other" fields, company descriptors (Q19-Q22), the single bonus item (Q24), the
#   results/comments fields and completion flags.
# Screens: no whole-row duplicates (0, pinned). PII: none.
# Item text: the statements are the raw column headers and the appendix; not shipped here.
import io
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import requests

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))
from irw_validate._checks import run_qc  # noqa: E402

OUT = REPO_ROOT / "automated_finding" / "irw_output"
OUT.mkdir(parents=True, exist_ok=True)
URL = ("https://data.mendeley.com/public-files/datasets/47jrp8w56h/files/6e6076a3-7311-4c7c-8bcd-49732d66142e/"
       "file_downloaded")
N_ROWS = 126
EXPECTED_DUP_ROWS = 0
ORDER = ["Saf", "Eth", "Eco", "Und", "Com", "Tru", "Reg", "Who", "Cmt"]
PAGE_F = ["Saf-F1", "Cmt-F2", "Eth-F3", "Eco-F4", "Und-F5", "Com-F6", "Tru-F7", "Reg-F8", "Who-F9", "Cmt-F10"]
LABELS = [f"{c}-{p}{i + 1}" for p in "ABCDE" for i, c in enumerate(ORDER)] + PAGE_F
TABLES = {"Saf": "safety_systems", "Eth": "ethics", "Eco": "external", "Und": "understanding",
          "Com": "communication", "Tru": "trust", "Reg": "regulation", "Who": "holism", "Cmt": "commitment"}
COVS = {
    "Q7 - What industry are you in?": ("cov_industry", {"Automotive": "automotive", "Medical devices": "medical_devices",
                                                        "Medizintechnik": "medical_devices", "Rail industry": "rail",
                                                        "Other": "other"}),
    "Q8 - How many years of professional experience in your industry do you have?": ("cov_experience_years", None),
    "Q9 - Please select your age group": ("cov_age_group", {"No response": None, ">65years": "gt65", ">65 years": "gt65"}),
    "Q23 - In which country are you predominantly active?": ("cov_country", None),
    "Language": ("cov_language", None),
}


def slug(v):
    return v if pd.isna(v) else re.sub(r"[^0-9a-z]+", "_", str(v).strip().lower().replace(">", "gt")).strip("_")


def main():
    r = requests.get(URL, timeout=300, headers={"User-Agent": "irw-pipeline/1.0"})
    r.raise_for_status()
    d = pd.read_excel(io.BytesIO(r.content), sheet_name="Rawdata (valid-only)")
    assert len(d) == N_ROWS and d["ID New"].is_unique, len(d)
    assert int(d.drop(columns=["ID New", "ID"]).duplicated().sum()) == EXPECTED_DUP_ROWS
    items = list(d.columns[3:58])
    assert all(c.startswith(f"Q{k} - How much do you agree") for c, k in zip(items, [1] * 9 + [2] * 9 + [3] * 9 +
                                                                                 [4] * 9 + [5] * 9 + [6] * 10))
    w = d[items].set_axis(LABELS, axis=1).replace({-1: np.nan, -2: np.nan})
    w.insert(0, "id", d["ID New"].astype(int))
    covs = []
    for src, (cov, mp) in COVS.items():
        v = d[src].astype("string").str.strip()
        if mp:
            v = v.map(lambda x: mp.get(x, x) if pd.notna(x) else x)
        w[cov] = v.map(slug).astype(object)
        covs.append(cov)
    total = 0
    for code, short in TABLES.items():
        name = f"maier_2022_psc_{short}"
        its = [lab for lab in LABELS if lab.startswith(code + "-")]
        t = w[["id"] + covs + its].melt(id_vars=["id"] + covs, var_name="item", value_name="resp").dropna(subset=["resp"])
        assert t["resp"].between(1, 5).all() and (t["resp"] % 1 == 0).all(), (name, sorted(t.resp.unique()))
        t["resp"] = t["resp"].astype(int)
        t = t[["id", "item", "resp"] + covs].sort_values(["id", "item"])
        fails = [c for c in run_qc(t, permitted_values=range(1, 6)) if c.status == "fail"]
        assert not fails, (name, fails)
        t.to_csv(OUT / f"{name}.csv", index=False)
        total += len(t)
        print(name, len(t), t.id.nunique(), t.item.nunique())
    print("total responses", total)


if __name__ == "__main__":
    main()
