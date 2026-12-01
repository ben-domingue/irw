#!/usr/bin/env python3
# Source: https://data.mendeley.com/datasets/289trw52t9
# DOI: 10.17632/289trw52t9 (data)
#   Tran XQ (2026). Evaluating teaching quality in blended learning environments [Data set]. Mendeley Data.
# License: CC BY 4.0 (Mendeley record)
# Data: Data_BL_260406.xlsx, sheet data: 472 lecturers and students in Vietnam, 62 indicators, 1-5 (codebook sheet:
#   1 strongly disagree .. 5 strongly agree). The record: "4 standards, 9 factors, and 62 indicators"; the codes are
#   Q_<standard><criterion>_<indicator> with standards C, I, P, Pt -- context, input, process, product (the CIPP
#   model), one table per standard. The Codebook sheet gives every indicator's English wording.
# Covariates: role (lecturer/student), gender, faculty, major, teaching experience (lecturers only), year of study
#   (students only).
# Screens: no timestamp column. 1 whole-row duplicate pair (rows 229, 397), 5 on nearly every indicator; kept.
# PII: none.
# Item text: not shipped this batch -- the Codebook sheet carries English wording for all 62 indicators; the
#   reliability sheets carry Vietnamese.
import io
import re
import sys
from pathlib import Path

import pandas as pd
import requests

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))
from irw_validate._checks import run_qc  # noqa: E402

OUT = REPO_ROOT / "automated_finding" / "irw_output"
OUT.mkdir(parents=True, exist_ok=True)
UA = {"User-Agent": "irw-pipeline/1.0"}
URL = "https://data.mendeley.com/public-files/datasets/289trw52t9/files/7ced0089-c5e0-48f0-9375-ecedd7af3e15/file_downloaded"
N_ROWS = 472
EXPECTED_DUP_ROWS = 1
ID_COL = "Respondent"
BLOCKS = {}
RANGES = {}
COVS = {"Role": "cov_role", "Gender": "cov_gender", "Falculty": "cov_faculty", "Major": "cov_major",
        "Teach_exp": "cov_teaching_experience", "Year of study": "cov_year_of_study"}
COV_FUNCS = {"cov_role": lambda v: {"Lecture": "lecturer", "Student": "student"}[v],
             "cov_teaching_experience": lambda v: v if pd.isna(v) else {"< 5 years": "under_5", "5–10 years": "5_10",
                                                                         "> 10 years": "over_10"}[v]}
NOT_CARRIED = {}
STD = {"C": "context", "I": "input", "P": "process", "Pt": "product"}


def load(content):
    d = pd.read_excel(io.BytesIO(content), sheet_name="data")
    d.columns = [str(c).strip() for c in d.columns]
    q = [c for c in d.columns if c.startswith("Q_")]
    assert len(q) == 62
    for k, v in STD.items():
        name = f"tran_2026_bl_{v}"
        BLOCKS[name] = [c for c in q if re.fullmatch(rf"Q_{k}\d_\d", c)]
        RANGES[name] = (1, 5)
    assert sum(len(v) for v in BLOCKS.values()) == 62
    return d



def get(url):
    r = requests.get(url, timeout=300, headers=UA)
    r.raise_for_status()
    return r.content


def slug(v):
    """lower-case snake form of a text covariate value"""
    return v if pd.isna(v) else re.sub(r"[^0-9a-z]+", "_", str(v).strip().lower()).strip("_")


def main():
    d = load(get(URL))
    assert len(d) == N_ROWS, len(d)
    items_all = [c for v in BLOCKS.values() for c in v]
    assert len(items_all) == len(set(items_all)), "item in two tables"
    # whole-row duplicate submissions, over the substantive columns (items + covariate sources)
    dups = int(d[items_all + list(COVS)].duplicated().sum())
    assert dups == EXPECTED_DUP_ROWS, ("whole-row duplicate submissions", dups)
    if ID_COL:
        assert not d[ID_COL].isna().any() and not d[ID_COL].duplicated().any(), "duplicate ids"
        d["id"] = d[ID_COL]
    else:
        d["id"] = range(1, len(d) + 1)
    for src, cov in COVS.items():
        if cov in COV_FUNCS:
            d[cov] = d[src].map(COV_FUNCS[cov])
        elif pd.api.types.is_numeric_dtype(d[src]):
            d[cov] = d[src]
        else:
            d[cov] = d[src].map(slug)
    covs = list(COVS.values())
    used = set(items_all) | set(COVS) | set(NOT_CARRIED) | {ID_COL, "id"} | set(covs)
    unbalanced = [c for c in d.columns if c not in used]
    assert not unbalanced, ("source columns neither shipped nor explained", unbalanced)
    shipped = set()
    total = 0
    for name, items in BLOCKS.items():
        assert len(name) <= 40 and name not in shipped, name
        assert all(c in d for c in items), [c for c in items if c not in d]
        lo, hi = RANGES[name]
        t = d[["id"] + covs + items].melt(id_vars=["id"] + covs, var_name="item", value_name="resp")
        t["resp"] = pd.to_numeric(t["resp"], errors="raise")
        t = t.dropna(subset=["resp"])
        assert t["resp"].between(lo, hi).all(), (name, sorted(t.resp.unique()))
        assert (t["resp"] % 1 == 0).all(), (name, "non-integer resp")
        t["resp"] = t["resp"].astype(int)
        t = t[["id", "item", "resp"] + covs].sort_values(["id", "item"])
        fails = [c for c in run_qc(t, permitted_values=range(lo, hi + 1)) if c.status == "fail"]
        assert not fails, (name, fails)
        shipped.add(name)
        t.to_csv(OUT / f"{name}.csv", index=False)
        total += len(t)
        print(name, len(t), t.id.nunique(), t.item.nunique())
    print("total responses", total)


if __name__ == "__main__":
    main()
