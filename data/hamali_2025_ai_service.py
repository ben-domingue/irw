#!/usr/bin/env python3
# Source: https://zenodo.org/records/15768030
# DOI: 10.5281/zenodo.15768030 (data)
#   Hamali S (2025). Raw data_Effect of Security_Privacy and Customer Satisfaction on E Commerce Consumer Trust
#   [Data set]. Zenodo.
# License: CC BY 4.0 (Zenodo record metadata)
# Data: "Data Engaging and Retaining Customers with AI Service Experience in E-commerce Application.xlsx", Sheet1:
#   row 1 names the demographics and three construct groups, row 2 the item codes, then 724 Indonesian e-commerce
#   users. The record title (security/privacy, satisfaction, trust) does not match the file, whose own name and
#   group headers are AI service experience, customer engagement and customer loyalty; the tables follow the file.
#   The record has no description, codebook or anchors; every response is within 1-5, so 1-5 (five-point).
# Tables, item = the deposit's code: _ai_service (ARS1-2, ARE1-2, AEM1-2 under "AI Service Experience"),
#   _engagement (CPR1-6, "Customer Engagement"), _loyalty (CSL1-8, "Customer Loyalty").
# Covariates: cov_gender, cov_age_group (generational bands as labelled). Region of residence (island group) is
#   dropped under the geographic-code rule; "E-Commerce used" is a multi-select platform list, not carried.
# Screens: no timestamp column; marginals unremarkable (all five options used on every item). 47 rows repeat another
#   row in every column but No.; 57 of the 67 rows involved are straightliners (all 3s, 4s or 5s) and the rest are
#   near-straight, all in the modal demographic cells (Jabodetabek, Gen Z) and scattered through the file (No. 5, 37,
#   109, ... 711), so they are read as respondents rather than copied submissions and kept. Pinned below.
# PII: none (no names, emails or free text beyond the platform list).
# Item text: not shipped -- codes only in the deposit; the wording is in the (unlinked) article.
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
URL = 'https://zenodo.org/api/records/15768030/files/Data%20Engaging%20and%20Retaining%20Customers%20with%20AI%20Service%20Experience%20in%20E-commerce%20Application.xlsx/content'
N_ROWS = 724
EXPECTED_DUP_ROWS = 47
ID_COL = 'No.'
WAVE_COL = None
COVS = {'Age Range': 'cov_age_group', 'Gender': 'cov_gender'}
COV_MAPS = {'cov_age_group': {'Gen X I (52-59)': 'gen_x_i_52_59',
                   'Gen X II (44-51)': 'gen_x_ii_44_51',
                   'Gen Z (18-27)': 'gen_z_18_27',
                   'Millennial I (37-43)': 'millennial_i_37_43',
                   'Millennial II (28-36)': 'millennial_ii_28_36'}}
BLOCKS = {'hamali_2025_ai_service': ['ARS1', 'ARS2', 'ARE1', 'ARE2', 'AEM1', 'AEM2'],
 'hamali_2025_engagement': ['CPR1', 'CPR2', 'CPR3', 'CPR4', 'CPR5', 'CPR6'],
 'hamali_2025_loyalty': ['CSL1', 'CSL2', 'CSL3', 'CSL4', 'CSL5', 'CSL6', 'CSL7', 'CSL8']}
# (lo, hi) response range per table
RANGES = {'hamali_2025_ai_service': (1, 5), 'hamali_2025_engagement': (1, 5), 'hamali_2025_loyalty': (1, 5)}
# source columns deliberately not shipped, with the reason
NOT_CARRIED = {'Current Region of Residence': 'geographic code (island group), dropped by rule',
 'E-Commerce used': 'multi-select platform list, not a scale item'}

def load(content):
    raw = pd.read_excel(io.BytesIO(content), header=None)
    cols = [str(raw.iat[0, j]).strip() if j < 5 else str(raw.iat[1, j]).strip() for j in range(raw.shape[1])]
    d = raw.iloc[2:].reset_index(drop=True)
    d.columns = cols
    d = d.dropna(how="all")
    d["No."] = d["No."].astype(int)
    return d


def prep(d):
    return d


def slug(v):
    """lower-case snake form of a text covariate value"""
    return v if pd.isna(v) else re.sub(r"[^0-9a-z]+", "_", str(v).strip().lower()).strip("_")


def main():
    r = requests.get(URL, timeout=300, headers={"User-Agent": "irw-pipeline/1.0"})
    r.raise_for_status()
    d = load(r.content)
    assert len(d) == N_ROWS, len(d)
    d = prep(d)
    dups = int(d.drop(columns=[c for c in (ID_COL,) if c], errors="ignore").duplicated().sum())
    assert dups == EXPECTED_DUP_ROWS, ("whole-row duplicate submissions", dups)
    if ID_COL:
        assert not d.duplicated([ID_COL] + ([WAVE_COL] if WAVE_COL else [])).any(), "duplicate ids"
        d["id"] = d[ID_COL]
    else:
        assert not WAVE_COL
        d["id"] = range(1, len(d) + 1)
    if WAVE_COL:
        d["wave"] = d[WAVE_COL]
    for src, cov in COVS.items():
        if cov in COV_MAPS:
            d[cov] = d[src].map(COV_MAPS[cov])
            assert d[cov].notna().sum() == d[src].notna().sum(), (cov, set(d[src].dropna()) - set(COV_MAPS[cov]))
        elif pd.api.types.is_numeric_dtype(d[src]):
            d[cov] = d[src]
        else:
            d[cov] = d[src].map(slug)
    covs = (["wave"] if WAVE_COL else []) + list(COVS.values())
    items_all = [c for v in BLOCKS.values() for c in v]
    assert len(items_all) == len(set(items_all)), "item in two tables"
    used = set(items_all) | set(COVS) | set(NOT_CARRIED) | {ID_COL, "id", WAVE_COL} | set(covs)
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
