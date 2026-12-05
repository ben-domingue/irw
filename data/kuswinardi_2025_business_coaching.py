#!/usr/bin/env python3
# Source: https://zenodo.org/records/18059883
# DOI: 10.5281/zenodo.18059883 (data)
#   Kuswinardi JW (2025). The Impact of Business Coaching on Founder Confidence and Entrepreneurial Orientation in
#   University Incubated Startups [Data set]. Zenodo.
# License: CC BY 4.0 (Zenodo record)
# Data: Underlying Data.xlsx: 220 founders of startups in Indonesian university incubators, coded columns, 1-5.
#   The deposit's APPENDIX.docx gives each block's items: BC_* business coaching (role x2, session focus x3,
#   result x2, satisfaction x3), Int_Fac1-2 "internal" and Exter_Fac1-2 "external" locus of control, Self_Eff1-4
#   self-efficacy, EO_1-9 entrepreneurial orientation. The two locus-of-control pairs ship as one 4-item table
#   (two items each is too few to stand alone). Response anchors are not in the deposit.
# Covariates: gender, age band, startup age, incubation duration, industry sector, revenue band.
# Screens: 17 rows answer every one of the 25 items alike (11 all 5, 4 all 1, 2 all 4) and are kept as
#   deposited; four pairs of them also share every covariate (R079/R096, R084/R095, R105/R108, R218/R220), pinned
#   below -- six coarse categorical covariates, so read as different founders. Among the other 203 rows one pair
#   repeats all 25 answers but differs in covariates, also kept.
#   Respondent ID (R001-R220, unique) is the id.
# PII: none.
# Item text: not shipped -- the wording is in the deposit's APPENDIX.docx; the self-efficacy block is the
#   General Self-Efficacy Scale's wording and the locus items are Rotter-style.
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
URL = "https://zenodo.org/api/records/18059883/files/Underlying%20Data.xlsx/content"
N_ROWS = 220
EXPECTED_STRAIGHTLINERS = 17
ID_COL = "Respondent ID"
EXPECTED_DUP_ROWS = 4
BLOCKS = {"kuswinardi_2025_business_coaching": ["BC_Role1", "BC_Role2", "BC_SesFoc1", "BC_SesFoc2", "BC_SesFoc3",
                                                "BC_Result1", "BC_Result2", "BC_Satis1", "BC_Satis2", "BC_Satis3"],
          "kuswinardi_2025_locus_of_control": ["Int_Fac1", "Int_Fac2", "Exter_Fac1", "Exter_Fac2"],
          "kuswinardi_2025_self_efficacy": [f"Self_Eff{i}" for i in range(1, 5)],
          "kuswinardi_2025_entrepreneurial_orient": [f"EO_{i}" for i in range(1, 10)]}
RANGES = {k: (1, 5) for k in BLOCKS}
COVS = {"Gender": "cov_gender", "Age": "cov_age_group", "Startup Establishment Year": "cov_startup_age",
        "Incubation Duration": "cov_incubation_duration", "Industry Sector": "cov_industry_sector",
        "Revenue Turnover": "cov_revenue_band"}
COV_FUNCS = {"cov_age_group": {"18\u201320 years": "18_20", "21\u201323 years": "21_23", "24\u201326 years": "24_26"}.get,
             "cov_startup_age": {"< 1 year": "under_1y", "1\u20132 years": "1_2y", "3\u20134 years": "3_4y"}.get,
             "cov_incubation_duration": {"< 6 months": "under_6m", "7\u201312 months": "7_12m",
                                         "18 months (1.5 years)": "18m", "24 months (2 years)": "24m",
                                         "> 24 months": "over_24m"}.get,
             "cov_revenue_band": {"< IDR 25,000,000": "under_25m", "IDR 25,000,001 \u2013 50,000,000": "25m_50m",
                                  "IDR 50,000,001 \u2013 75,000,000": "50m_75m",
                                  "IDR 75,000,001 \u2013 100,000,000": "75m_100m", ">IDR 100,000,000": "over_100m"}.get}
NOT_CARRIED = {}


def load(content):
    d = pd.read_excel(io.BytesIO(content), sheet_name="Sheet1")
    d.columns = [str(c).strip() for c in d.columns]
    for c in COVS:
        d[c] = d[c].astype(str).str.strip()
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
    # whole-row duplicates over the substantive columns, after the drops made in load()
    dups = int(d[items_all + list(COVS)].duplicated().sum())
    assert dups == EXPECTED_DUP_ROWS, ("whole-row duplicate submissions", dups)
    straight = int((d[items_all].apply(pd.to_numeric).nunique(axis=1) == 1).sum())
    assert straight == EXPECTED_STRAIGHTLINERS, ("straightliners", straight)
    if ID_COL:
        assert not d[ID_COL].isna().any() and not d[ID_COL].duplicated().any(), "duplicate ids"
        d["id"] = d[ID_COL]
    else:
        d["id"] = range(1, len(d) + 1)
    for src, cov in COVS.items():
        if cov in COV_FUNCS:
            d[cov] = d[src].map(COV_FUNCS[cov])
            assert d[cov].notna().sum() == d[src].notna().sum(), ("unmapped covariate value", cov,
                                                                   sorted(d.loc[d[cov].isna(), src].dropna().unique()))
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
        assert len(items) >= 2, (name, "single-item table")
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
