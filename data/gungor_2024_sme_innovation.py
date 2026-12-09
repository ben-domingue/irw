#!/usr/bin/env python3
# Source: https://doi.org/10.6084/m9.figshare.25375963.v1
# DOI: 10.6084/m9.figshare.25375963.v1 (data)
#   Gungor A (2024). The influence of ambidextrous leadership, entrepreneurial orientation, and organisational innovation on firm performance.xlsx [Data set]. figshare. https://doi.org/10.6084/m9.figshare.25375963.v1
# License: CC BY 4.0 (figshare record)
# Data: the single xlsx in the record, Sheet1 (header on row 2), 344 respondents, 1-7. Block codes are the
#   deposit's; OB/CB (opening/closing behaviours), IN/RT/PA (EO dimensions) and FP follow the record's constructs;
#   TI, MI, CS, ME are not expanded anywhere in the deposit.
# Covariates: age, gender, position level, industry, company age, number of employees.
# Screens: whole-row duplicates over items + covariate sources pinned below; none.
# PII: state / territory column dropped (geographic).
# Item text: not shipped -- codes only in the deposit.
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
URL = 'https://ndownloader.figshare.com/files/44949427'
# member of the deposit zip read (None: URL is the file itself)
ZIP_MEMBER = None
N_ROWS = 344
# whole-row duplicates over items + covariate sources, each examined (see header)
EXPECTED_DUP_ROWS = 0
ID_COL = 'CaseNumber'
COVS = {'1. Age': 'cov_age',
 '2. Gender': 'cov_gender',
 'position': 'cov_position',
 'industry': 'cov_industry',
 '6. CompanyAge': 'cov_company_age',
 '7. NumberOfEmployees': 'cov_employees'}
COV_MAPS = {'cov_gender': {'Male': 'male', 'Female': 'female'}}
RENAME = {}
BLOCKS = {'gungor_2024_ob': ['OB1', 'OB2', 'OB3', 'OB4', 'OB5', 'OB6', 'OB7'],
 'gungor_2024_cb': ['CB1', 'CB2', 'CB3', 'CB4', 'CB5', 'CB6', 'CB7'],
 'gungor_2024_in': ['IN1', 'IN2', 'IN3'],
 'gungor_2024_rt': ['RT1', 'RT2', 'RT3'],
 'gungor_2024_pa': ['PA1', 'PA2', 'PA3'],
 'gungor_2024_ti': ['TI1', 'TI2', 'TI3', 'TI4'],
 'gungor_2024_mi': ['MI1', 'MI2', 'MI3'],
 'gungor_2024_cs': ['CS1', 'CS2', 'CS3', 'CS4'],
 'gungor_2024_me': ['ME1', 'ME2', 'ME3', 'ME4'],
 'gungor_2024_fp': ['FP1', 'FP2', 'FP3', 'FP4']}
# (lo, hi) response range per table
RANGES = {'gungor_2024_ob': (1, 7),
 'gungor_2024_cb': (1, 7),
 'gungor_2024_in': (1, 7),
 'gungor_2024_rt': (1, 7),
 'gungor_2024_pa': (1, 7),
 'gungor_2024_ti': (1, 7),
 'gungor_2024_mi': (1, 7),
 'gungor_2024_cs': (1, 7),
 'gungor_2024_me': (1, 7),
 'gungor_2024_fp': (1, 7)}
# values set to missing per table (documented sentinel / out-of-range codes)
DROP_VALUES = {}
# source columns deliberately not shipped, with the reason
NOT_CARRIED = {'5. StateTerritory': 'state / territory (geographic), dropped',
 '2. Gender.1': 'numeric copy of gender',
 '4. Industry': 'replaced by slugged industry',
 '3. Position': 'replaced by slugged position'}
# long panels: prep() returns one row per person x wave in column "wave"; tables listed here keep the wave column,
# the rest use wave == WAVE_BASE rows only
WAVE_TABLES = set()
WAVE_BASE = 1


def load(content):
    return pd.read_excel(io.BytesIO(content), sheet_name=0, header=1)


def slug(v):
    """lower-case snake form of a text covariate value"""
    return v if pd.isna(v) else re.sub(r"[^0-9a-z]+", "_", str(v).strip().lower()).strip("_")


def prep(d):
    """Header is the sheet's second row. Industry and position are text; slugged ('Blank' set missing). The state /
    territory column is dropped (geographic). The text gender column and its numeric twin agree; the text one is used."""
    d = d[d["CaseNumber"].notna()].copy()
    d["industry"] = d["4. Industry"].map(slug).replace({"blank": np.nan})
    d["position"] = d["3. Position"].map(slug)
    return d.drop(columns=["4. Industry", "3. Position", "5. StateTerritory", "2. Gender.1"])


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
