#!/usr/bin/env python3
# Source: https://zenodo.org/records/20379790
# DOI: 10.5281/zenodo.20379790 (data)
#   Hindarwati EN (2026). Achieving Competitive Advantage: The Role of Digital Leadership and Digital
#   Transformation in SMEs [Data set]. Zenodo.
# License: CC BY 4.0 (Zenodo record metadata)
# Data: "Rekap Hasil Responden.xlsx", sheet "Rekap Responden": Google Forms export, 230 owners/managers of SMEs in
#   Jabodetabek that already use digital tools. Items are coded IP1-4, TB1-4, LGC1-4, OF1-4, TI1-5, IG1-4, DC1-4,
#   CL1-4, PI1-4, SD1-4, BD1-4. The record has no description, codebook or anchors; every response is within 1-5, so
#   1-5 (five-point).
# Tables: one per code prefix, hindarwati_2026_<prefix>, item = the deposit's code. The prefixes are not expanded
#   anywhere in the deposit, so the tables carry the codes and no construct names (the title names digital
#   leadership, digital transformation and competitive advantage, which do not map one-to-one onto 11 prefixes).
#   This is a different deposit from hindarwati_2025_* (zenodo 16777901, Gen Z employees).
# Covariates: cov_gender, cov_business_type, cov_business_age, cov_education (as labelled, slugged Indonesian).
#   The two screening questions (in Jabodetabek? owner/manager using digital tools?) are "Ya" for everyone: not carried.
# Screens: timestamps span 9 days, median gap 9.6 min; no whole-row duplicates; 22 rows share an item pattern
#   with another, all near-straightline (all 5s but one 4, or one long 3/4/5 pattern twice) and with different
#   demographics and timestamps hours apart, read as respondents rather than copies.
# PII: none (no names or emails).
# Item text: not shipped -- codes only in the deposit.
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
URL = 'https://zenodo.org/api/records/20379790/files/Rekap%20Hasil%20Responden.xlsx/content'
N_ROWS = 230
EXPECTED_DUP_ROWS = 0
ID_COL = None
WAVE_COL = None
COVS = {'Berapa lama usaha saya telah beroperasi?': 'cov_business_age',
 'Gender': 'cov_gender',
 'Jenis Usaha': 'cov_business_type',
 'Pendidikan Terakhir': 'cov_education'}
COV_MAPS = {}
BLOCKS = {'hindarwati_2026_ip': ['IP1', 'IP2', 'IP3', 'IP4'],
 'hindarwati_2026_tb': ['TB1', 'TB2', 'TB3', 'TB4'],
 'hindarwati_2026_lgc': ['LGC1', 'LGC2', 'LGC3', 'LGC4'],
 'hindarwati_2026_of': ['OF1', 'OF2', 'OF3', 'OF4'],
 'hindarwati_2026_ti': ['TI1', 'TI2', 'TI3', 'TI4', 'TI5'],
 'hindarwati_2026_ig': ['IG1', 'IG2', 'IG3', 'IG4'],
 'hindarwati_2026_dc': ['DC1', 'DC2', 'DC3', 'DC4'],
 'hindarwati_2026_cl': ['CL1', 'CL2', 'CL3', 'CL4'],
 'hindarwati_2026_pi': ['PI1', 'PI2', 'PI3', 'PI4'],
 'hindarwati_2026_sd': ['SD1', 'SD2', 'SD3', 'SD4'],
 'hindarwati_2026_bd': ['BD1', 'BD2', 'BD3', 'BD4']}
# (lo, hi) response range per table
RANGES = {'hindarwati_2026_ip': (1, 5),
 'hindarwati_2026_tb': (1, 5),
 'hindarwati_2026_lgc': (1, 5),
 'hindarwati_2026_of': (1, 5),
 'hindarwati_2026_ti': (1, 5),
 'hindarwati_2026_ig': (1, 5),
 'hindarwati_2026_dc': (1, 5),
 'hindarwati_2026_cl': (1, 5),
 'hindarwati_2026_pi': (1, 5),
 'hindarwati_2026_sd': (1, 5),
 'hindarwati_2026_bd': (1, 5)}
# source columns deliberately not shipped, with the reason
NOT_CARRIED = {'SCREEN_JABODETABEK': "screening question, constant 'Ya'",
 'SCREEN_OWNER': "screening question, constant 'Ya'",
 'Timestamp': 'timestamp'}

def load(content):
    d = pd.read_excel(io.BytesIO(content))
    d.columns = [str(c).strip() for c in d.columns]
    d = d.rename(columns={d.columns[1]: "SCREEN_JABODETABEK", d.columns[2]: "SCREEN_OWNER"})
    return d


def prep(d):
    assert (d["SCREEN_JABODETABEK"] == "Ya").all() and (d["SCREEN_OWNER"] == "Ya").all()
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
