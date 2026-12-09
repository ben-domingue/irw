#!/usr/bin/env python3
# Source: https://data.mendeley.com/datasets/skbk2rv5wz
# DOI: 10.17632/skbk2rv5wz.1 (data)
#   RODRIGUEZ M (2026). Sobrecarga del cuidador de a pacientes con esquizofrenia o trastorno esquizoafectivo asociada al cambio de antipsicótico oral a inyectable [Data set]. Mendeley Data. https://doi.org/10.17632/skbk2rv5wz.1
# License: CC BY 4.0 (Mendeley Data record)
# Data: the deposit workbook (two copies, identical; header on row 3), 200 rows. ZBI-22 0-4 at two waves (ORAL Z,
#   ILD Z); wave-2 answers for all 200 (one incomplete).
# Cleaning: six wave-1 cells with value 5 (ORAL Z6 2 cells, ORAL Z17 4 cells; every other ZBI value 0-4) set missing.
# Covariates: patient sex and age (codes as deposited).
# Screens: whole-row duplicates over items + covariate sources pinned below; none.
# PII: patient clinical columns (diagnosis, medications, doses, PANSS) not carried.
# Item text: not shipped -- codes only in the deposit.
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
URL = 'https://data.mendeley.com/public-api/zip/skbk2rv5wz/download/1'
# member of the deposit zip read (None: URL is the file itself)
ZIP_MEMBER = 'Sobrecarga del cuidador de a pacientes con esquizo/Base de datos - Sobrecarga del cuidador de a pacientes con esquizofrenia o trastorno esquizoafectivo.xlsx'
N_ROWS = 400
# whole-row duplicates over items + covariate sources, each examined (see header)
EXPECTED_DUP_ROWS = 0
ID_COL = 'pid'
COVS = {'SEXO': 'cov_patient_sex', 'EDAD': 'cov_patient_age'}
COV_MAPS = {}
RENAME = {}
BLOCKS = {'rodriguez_2026_zbi': ['zbi_1',
                        'zbi_2',
                        'zbi_3',
                        'zbi_4',
                        'zbi_5',
                        'zbi_6',
                        'zbi_7',
                        'zbi_8',
                        'zbi_9',
                        'zbi_10',
                        'zbi_11',
                        'zbi_12',
                        'zbi_13',
                        'zbi_14',
                        'zbi_15',
                        'zbi_16',
                        'zbi_17',
                        'zbi_18',
                        'zbi_19',
                        'zbi_20',
                        'zbi_21',
                        'zbi_22']}
# (lo, hi) response range per table
RANGES = {'rodriguez_2026_zbi': (0, 4)}
# values set to missing per table (documented sentinel / out-of-range codes)
DROP_VALUES = {'rodriguez_2026_zbi': [5]}
# source columns deliberately not shipped, with the reason
NOT_CARRIED = {}
# long panels: prep() returns one row per person x wave in column "wave"; tables listed here keep the wave column,
# the rest use wave == WAVE_BASE rows only
WAVE_TABLES = {'rodriguez_2026_zbi'}
WAVE_BASE = 1


def load(content):
    return pd.read_excel(io.BytesIO(content), sheet_name=0, header=2)


def slug(v):
    """lower-case snake form of a text covariate value"""
    return v if pd.isna(v) else re.sub(r"[^0-9a-z]+", "_", str(v).strip().lower()).strip("_")


def prep(d):
    """one row per caregiver x wave: wave 1 = 'ORAL Z1-22' (patient on oral antipsychotic), wave 2 = 'ILD Z 1-22'
    (after the switch to a long-acting injectable). Patient sex and age carried; diagnosis, medication, dose,
    illness duration, PANSS scores, satisfaction single items, main-caregiver code (undocumented) and totals not carried."""
    d = d.rename(columns=lambda c: str(c).strip())
    d["pid"] = range(1, len(d) + 1)
    out = []
    for w, pre in [(1, "ORAL Z"), (2, "ILD Z ")]:
        x = d[["pid", "SEXO", "EDAD"]].copy()
        x["wave"] = w
        for i in range(1, 23):
            x[f"zbi_{i}"] = d[f"{pre}{i}"]
        out.append(x[x[[f"zbi_{i}" for i in range(1, 23)]].notna().any(axis=1)])
    return pd.concat(out, ignore_index=True)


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
