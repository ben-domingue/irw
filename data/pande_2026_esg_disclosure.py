#!/usr/bin/env python3
# Source: https://data.mendeley.com/datasets/tjy98rw9sg
# DOI: 10.17632/tjy98rw9sg.1 (data)
#   Pande S, Singh SP, Chowdhary P, Pandey A, Dixit S (2026). A Survey Dataset on ESG Disclosure Quality, Investor Trust and Investment Intention among Indian Investors [Data set]. Mendeley Data. https://doi.org/10.17632/tjy98rw9sg.1
# License: CC BY 4.0 (Mendeley Data record)
# Data: Data.xlsx, sheet Data, 608 respondents, 1-5; block names from the record description.
# Covariates: gender, age group, education, occupation (text, slugged).
# Screens: whole-row duplicates over items + covariate sources pinned below; none.
# PII: none
# Item text: not shipped -- cheap later: Questionnaire.docx and Code Book.docx in the deposit carry the item wording.
import io
import os
import re
import sys
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd
import requests

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))
from irw_validate._checks import run_qc  # noqa: E402

OUT = Path(os.environ.get("IRW_OUT_DIR") or REPO_ROOT / "automated_finding" / "irw_output")
OUT.mkdir(parents=True, exist_ok=True)
URL = 'https://data.mendeley.com/public-api/zip/tjy98rw9sg/download/1'
# member of the deposit zip read (None: URL is the file itself)
ZIP_MEMBER = 'A Survey Dataset on ESG Disclosure Quality, Invest/Data.xlsx'
N_ROWS = 608
# whole-row duplicates over items + covariate sources, each examined (see header)
EXPECTED_DUP_ROWS = 0
ID_COL = None
COVS = {'Gender': 'cov_gender', 'Age Group': 'cov_age_group', 'Education': 'cov_education', 'Occupation': 'cov_occupation'}
COV_MAPS = {}
RENAME = {}
BLOCKS = {'pande_2026_esg_transparency': ['RT1', 'RT2', 'RT3', 'RT4', 'RT5'],
 'pande_2026_esg_credibility': ['DC1', 'DC2', 'DC3', 'DC4', 'DC5'],
 'pande_2026_esg_compliance': ['RC1', 'RC2', 'RC3', 'RC4', 'RC5'],
 'pande_2026_esg_disclosure_quality': ['EDQ1', 'EDQ2', 'EDQ3', 'EDQ4', 'EDQ5', 'EDQ6'],
 'pande_2026_esg_trust': ['IT1', 'IT2', 'IT3', 'IT4', 'IT5'],
 'pande_2026_esg_intention': ['II1', 'II2', 'II3', 'II4', 'II5']}
# (lo, hi) response range per table
RANGES = {'pande_2026_esg_transparency': (1, 5),
 'pande_2026_esg_credibility': (1, 5),
 'pande_2026_esg_compliance': (1, 5),
 'pande_2026_esg_disclosure_quality': (1, 5),
 'pande_2026_esg_trust': (1, 5),
 'pande_2026_esg_intention': (1, 5)}
# values set to missing per table (documented sentinel / out-of-range codes)
DROP_VALUES = {}
# source columns deliberately not shipped, with the reason
NOT_CARRIED = {'Age 18 or Above': 'screening question, constant Yes',
 'Residing in India': 'screening question, constant Yes',
 'ESG Awareness': 'screening question, constant Yes',
 'Investment Awareness': 'screening question, constant Yes',
 'Monthly Income': 'single investment-profile or ESG-attitude question',
 'Investment Status': 'single investment-profile or ESG-attitude question',
 'Investment Experience': 'single investment-profile or ESG-attitude question',
 'Equity Shares': 'single investment-profile or ESG-attitude question',
 'Mutual Funds': 'single investment-profile or ESG-attitude question',
 'ETFs': 'single investment-profile or ESG-attitude question',
 'Bonds Debentures': 'single investment-profile or ESG-attitude question',
 'Fixed Deposits': 'single investment-profile or ESG-attitude question',
 'Retirement Pension': 'single investment-profile or ESG-attitude question',
 'Government Securities': 'single investment-profile or ESG-attitude question',
 'Investment Decision Frequency': 'single investment-profile or ESG-attitude question',
 'ESG Familiarity': 'single investment-profile or ESG-attitude question',
 'ESG Consideration Frequency': 'single investment-profile or ESG-attitude question',
 'Primary Information Source': 'single investment-profile or ESG-attitude question',
 'Read ESG Sustainability BRSR': 'single investment-profile or ESG-attitude question',
 'ESG Importance vs Financial': 'single investment-profile or ESG-attitude question',
 'Poor ESG Disclosure Discourages Investment': 'single investment-profile or ESG-attitude question',
 'Independent Verification Increases Willingness': 'single investment-profile or ESG-attitude question',
 'Most Important ESG Dimension': 'single investment-profile or ESG-attitude question',
 'Greenwashing Detection Confidence': 'single investment-profile or ESG-attitude question'}
# long panels: prep() returns one row per person x wave in column "wave"; tables listed here keep the wave column,
# the rest use wave == WAVE_BASE rows only
WAVE_TABLES = set()
WAVE_BASE = 1


def load(content):
    return pd.read_excel(io.BytesIO(content), sheet_name='Data', header=0)


def slug(v):
    """lower-case snake form of a text covariate value"""
    return v if pd.isna(v) else re.sub(r"[^0-9a-z]+", "_", str(v).strip().lower()).strip("_")


def prep(d):
    """Demographic answers are text; slugged."""
    for c in ["Gender", "Age Group", "Education", "Occupation"]:
        d[c] = d[c].map(slug)
    return d


def main():
    r = requests.get(URL, timeout=300, headers={"User-Agent": "irw-pipeline/1.0"})
    r.raise_for_status()
    content = zipfile.ZipFile(io.BytesIO(r.content)).read(ZIP_MEMBER) if ZIP_MEMBER else r.content
    d = load(content)
    d.columns = [str(c).strip() for c in d.columns]
    d = d.rename(columns=RENAME)
    d = prep(d)
    assert len(d) == N_ROWS, len(d)
    if ID_COL:
        assert (d[[ID_COL, "wave"]] if "wave" in d else d[ID_COL]).duplicated().sum() == 0, "duplicate ids"
        d["id"] = d[ID_COL]
    else:
        d["id"] = range(1, len(d) + 1)
    for src, cov in COVS.items():
        if cov in COV_MAPS:
            d[src] = d[src].map(lambda v: v.strip() if isinstance(v, str) else v)
            d[cov] = d[src].map(COV_MAPS[cov])
            assert d[cov].notna().sum() == d[src].notna().sum(), (cov, set(d[src].dropna()) - set(COV_MAPS[cov]))
        else:
            d[cov] = d[src]
    covs = list(dict.fromkeys(COVS.values()))
    items_all = [c for v in BLOCKS.values() for c in v]
    assert len(items_all) == len(set(items_all)), "item in two tables"
    dup_cols = items_all + [c for c in COVS if c not in items_all] + (["wave"] if "wave" in d else [])
    dups = int(d[dup_cols].duplicated().sum())
    assert dups == EXPECTED_DUP_ROWS, ("whole-row duplicates", dups)
    used = set(items_all) | set(COVS) | set(NOT_CARRIED) | {ID_COL, "id", "wave"} | set(covs)
    unbalanced = [c for c in d.columns if c not in used]
    assert not unbalanced, ("source columns neither shipped nor explained", unbalanced)
    shipped = set()
    total = 0
    for name, items in BLOCKS.items():
        assert len(name) <= 40 and name not in shipped, name
        assert all(c in d for c in items), [c for c in items if c not in d]
        lo, hi = RANGES[name]
        wv = ["wave"] if name in WAVE_TABLES else []
        src = d if (wv or "wave" not in d) else d[d["wave"] == WAVE_BASE]
        t = src[["id"] + wv + covs + items].melt(id_vars=["id"] + wv + covs, var_name="item", value_name="resp")
        t["resp"] = pd.to_numeric(t["resp"], errors="raise")
        if name in DROP_VALUES:
            t.loc[t["resp"].isin(DROP_VALUES[name]), "resp"] = np.nan
        t = t.dropna(subset=["resp"])
        assert t["resp"].between(lo, hi).all(), (name, sorted(t.resp.unique()))
        assert (t["resp"] % 1 == 0).all(), (name, "non-integer resp")
        t["resp"] = t["resp"].astype(int)
        t = t[["id", "item", "resp"] + wv + covs].sort_values(["id"] + wv + ["item"])
        fails = [c for c in run_qc(t, permitted_values=range(lo, hi + 1)) if c.status == "fail"]
        assert not fails, (name, fails)
        shipped.add(name)
        t.to_csv(OUT / f"{name}.csv", index=False)
        total += len(t)
        print(name, len(t), t.id.nunique(), t.item.nunique())
    print("total responses", total)


if __name__ == "__main__":
    main()
