#!/usr/bin/env python3
# Source: https://zenodo.org/records/5996575
# DOI: 10.5281/zenodo.5996575 (data)
#   Tandoh I, Duffour KA, Essandoh M, Amoako RN (2022). Corporate Governance, Corporate Social Responsibility and Corporate Sustainability: The Moderating Role of Top Management Commitment [Data set]. Zenodo. https://doi.org/10.5281/zenodo.5996575
# License: CC BY 4.0 (Zenodo record)
# Data: the deposit's Qualtrics .sav, 397 respondents, 1-5 (strongly disagree .. strongly agree). Block names
#   checked against the deposit's own composites: MEAN_SOC = mean(S3-S6), MEAN_ENT = mean(EN1-EN3), MEAN_ECON =
#   mean(EC2-EC4), MEAN_COMMT = mean(CT1-CT4) (top management commitment, the title's moderator), MEAN_SUS =
#   mean(SU1-SU5), each exact in all 397 rows. C, SZ, ON, CD have no composite or label; codes kept.
# Covariates: gender, education, work area, annual revenue band, industry (SPSS codes; value labels in the .sav).
# Screens: whole-row duplicates over items + covariate sources pinned below; none.
# PII: none
# Item text: not shipped -- the .sav has value labels only, no variable labels.
import io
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

OUT = REPO_ROOT / "automated_finding" / "irw_output"
OUT.mkdir(parents=True, exist_ok=True)
URL = 'https://zenodo.org/api/records/5996575/files/DATA%20SET%20-%20CORPORATE%20GOVERNANCE%20AND%20SUSTAINABILITY_October%2021,%202021_22.40.sav/content'
# member of the deposit zip read (None: URL is the file itself)
ZIP_MEMBER = None
N_ROWS = 397
# whole-row duplicates over items + covariate sources, each examined (see header)
EXPECTED_DUP_ROWS = 0
ID_COL = None
COVS = {'Gender': 'cov_gender',
 'Education': 'cov_education',
 'Work_exp': 'cov_work_area',
 'Annual_Revenue': 'cov_annual_revenue',
 'Industry_type': 'cov_industry'}
COV_MAPS = {}
RENAME = {}
BLOCKS = {'tandoh_2022_social_csr': ['S3', 'S4', 'S5', 'S6'],
 'tandoh_2022_environmental_csr': ['EN1', 'EN2', 'EN3'],
 'tandoh_2022_economic_csr': ['EC2', 'EC3', 'EC4'],
 'tandoh_2022_c': ['C1', 'C2', 'C3', 'C4'],
 'tandoh_2022_sz': ['SZ1', 'SZ2', 'SZ3'],
 'tandoh_2022_on': ['ON1', 'ON2', 'ON3'],
 'tandoh_2022_cd': ['CD1', 'CD2', 'CD3'],
 'tandoh_2022_top_mgmt_commitment': ['CT1', 'CT2', 'CT3', 'CT4'],
 'tandoh_2022_sustainability': ['SU1', 'SU2', 'SU3', 'SU4', 'SU5']}
# (lo, hi) response range per table
RANGES = {'tandoh_2022_social_csr': (1, 5),
 'tandoh_2022_environmental_csr': (1, 5),
 'tandoh_2022_economic_csr': (1, 5),
 'tandoh_2022_c': (1, 5),
 'tandoh_2022_sz': (1, 5),
 'tandoh_2022_on': (1, 5),
 'tandoh_2022_cd': (1, 5),
 'tandoh_2022_top_mgmt_commitment': (1, 5),
 'tandoh_2022_sustainability': (1, 5)}
# values set to missing per table (documented sentinel / out-of-range codes)
DROP_VALUES = {}
# source columns deliberately not shipped, with the reason
NOT_CARRIED = {'MEAN_SOC': 'derived composite (block mean / z-score / product)',
 'MEAN_ENT': 'derived composite (block mean / z-score / product)',
 'MEAN_ECON': 'derived composite (block mean / z-score / product)',
 'ZMEAN_SOC': 'derived composite (block mean / z-score / product)',
 'ZMEAN_ENT': 'derived composite (block mean / z-score / product)',
 'ZMEAN_ECON': 'derived composite (block mean / z-score / product)',
 'MEAN_COMMT': 'derived composite (block mean / z-score / product)',
 'ZMEAN_COMMT': 'derived composite (block mean / z-score / product)',
 'SOC_COMMT': 'derived composite (block mean / z-score / product)',
 'ENT_COMMT': 'derived composite (block mean / z-score / product)',
 'ECON_COMTT': 'derived composite (block mean / z-score / product)',
 'MEAN_SUS': 'derived composite (block mean / z-score / product)',
 'ZMEAN_SUS': 'derived composite (block mean / z-score / product)'}
# long panels: prep() returns one row per person x wave in column "wave"; tables listed here keep the wave column,
# the rest use wave == WAVE_BASE rows only
WAVE_TABLES = set()
WAVE_BASE = 1


def load(content):
    import pyreadstat, tempfile
    with tempfile.NamedTemporaryFile(suffix=".sav") as f:
        f.write(content); f.flush()
        d, _ = pyreadstat.read_sav(f.name, user_missing=False)
    return d


def slug(v):
    """lower-case snake form of a text covariate value"""
    return v if pd.isna(v) else re.sub(r"[^0-9a-z]+", "_", str(v).strip().lower()).strip("_")


def prep(d):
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
