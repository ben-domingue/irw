#!/usr/bin/env python3
# Source: https://doi.org/10.6084/m9.figshare.33086333.v1
# DOI: 10.6084/m9.figshare.33086333.v1 (data)
#   Kiranantawat B (2026). Data for Research "Transitioning towards SMEs’ Sustainability: The Interconnection between Green Dynamic Capability, Green Innovation, and Organizational Agility" [Data set]. figshare. https://doi.org/10.6084/m9.figshare.33086333.v1
# License: CC BY 4.0 (figshare record)
# Data: Data.xlsx, sheet 'Dissertation Data (Changed 2)', 284 respondents, 1-7. The record title names green dynamic
#   capability, green innovation and organizational agility; the composite GDC averages GOSMC/GIC/GOMC, SP averages
#   FNP/ENP/SCP. IC, GC, IOE and KC are left as codes.
# Covariates: gender, age band, education, management level, company industry/age/size/revenue, business type (deposited codes).
# Screens: whole-row duplicates over items + covariate sources pinned below; none.
# PII: company location dropped (geographic).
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
URL = 'https://ndownloader.figshare.com/files/66975191'
# member of the deposit zip read (None: URL is the file itself)
ZIP_MEMBER = None
N_ROWS = 284
# whole-row duplicates over items + covariate sources, each examined (see header)
EXPECTED_DUP_ROWS = 0
ID_COL = 'ID'
COVS = {'Gender': 'cov_gender',
 'Age': 'cov_age_band',
 'Education': 'cov_education',
 'Manage_lev': 'cov_management_level',
 'Com_in': 'cov_company_industry',
 'Com_age': 'cov_company_age',
 'Com_size': 'cov_company_size',
 'Com_rev': 'cov_company_revenue',
 'Bussi_type': 'cov_business_type'}
COV_MAPS = {}
RENAME = {}
BLOCKS = {'kiranantawat_2026_gdc_gosmc': ['GOSMC1', 'GOSMC2', 'GOSMC3', 'GOSMC4', 'GOSMC5'],
 'kiranantawat_2026_gdc_gic': ['GIC1', 'GIC2', 'GIC3', 'GIC4', 'GIC5'],
 'kiranantawat_2026_gdc_gomc': ['GOMC1', 'GOMC2', 'GOMC3', 'GOMC4', 'GOMC5', 'GOMC6', 'GOMC7'],
 'kiranantawat_2026_oa_ic': ['IC1', 'IC2', 'IC3', 'IC4', 'IC5', 'IC6', 'IC7', 'IC8'],
 'kiranantawat_2026_oa_gc': ['GC1', 'GC2', 'GC3', 'GC4', 'GC5', 'GC6', 'GC7', 'GC8', 'GC9', 'GC10', 'GC11', 'GC12'],
 'kiranantawat_2026_oa_ioe': ['IOE1', 'IOE2', 'IOE3', 'IOE4', 'IOE5', 'IOE6', 'IOE7', 'IOE8', 'IOE9'],
 'kiranantawat_2026_oa_kc': ['KC1', 'KC2', 'KC3', 'KC4', 'KC5', 'KC6'],
 'kiranantawat_2026_green_innovation': ['GI1', 'GI2', 'GI3', 'GI4', 'GI5', 'GI6', 'GI7', 'GI8'],
 'kiranantawat_2026_financial_perf': ['FNP1', 'FNP2', 'FNP3', 'FNP4', 'FNP5'],
 'kiranantawat_2026_environmental_perf': ['ENP1', 'ENP2', 'ENP3', 'ENP4', 'ENP5', 'ENP6'],
 'kiranantawat_2026_social_performance': ['SCP1', 'SCP2', 'SCP3', 'SCP4', 'SCP5', 'SCP6', 'SCP7'],
 'kiranantawat_2026_org_agility': ['OA1', 'OA2', 'OA3', 'OA4', 'OA5', 'OA6', 'OA7']}
# (lo, hi) response range per table
RANGES = {'kiranantawat_2026_gdc_gosmc': (1, 7),
 'kiranantawat_2026_gdc_gic': (1, 7),
 'kiranantawat_2026_gdc_gomc': (1, 7),
 'kiranantawat_2026_oa_ic': (1, 7),
 'kiranantawat_2026_oa_gc': (1, 7),
 'kiranantawat_2026_oa_ioe': (1, 7),
 'kiranantawat_2026_oa_kc': (1, 7),
 'kiranantawat_2026_green_innovation': (1, 7),
 'kiranantawat_2026_financial_perf': (1, 7),
 'kiranantawat_2026_environmental_perf': (1, 7),
 'kiranantawat_2026_social_performance': (1, 7),
 'kiranantawat_2026_org_agility': (1, 7)}
# values set to missing per table (documented sentinel / out-of-range codes)
DROP_VALUES = {}
# source columns deliberately not shipped, with the reason
NOT_CARRIED = {'Gender1': 'dummy expansion of a shipped covariate',
 'Gender2': 'dummy expansion of a shipped covariate',
 'Gender3': 'dummy expansion of a shipped covariate',
 'Age1': 'dummy expansion of a shipped covariate',
 'Age2': 'dummy expansion of a shipped covariate',
 'Age3': 'dummy expansion of a shipped covariate',
 'Age4': 'dummy expansion of a shipped covariate',
 'Age5': 'dummy expansion of a shipped covariate',
 'Edu1': 'dummy expansion of a shipped covariate',
 'Edu2': 'dummy expansion of a shipped covariate',
 'Edu3': 'dummy expansion of a shipped covariate',
 'Edu4': 'dummy expansion of a shipped covariate',
 'Edu5': 'dummy expansion of a shipped covariate',
 'Manage_lev1': 'dummy expansion of a shipped covariate',
 'Manage_lev2': 'dummy expansion of a shipped covariate',
 'Manage_lev3': 'dummy expansion of a shipped covariate',
 'Com_in1': 'dummy expansion of a shipped covariate',
 'Com_in2': 'dummy expansion of a shipped covariate',
 'Com_in3': 'dummy expansion of a shipped covariate',
 'Com_in4': 'dummy expansion of a shipped covariate',
 'Com_in5': 'dummy expansion of a shipped covariate',
 'Com_age1': 'dummy expansion of a shipped covariate',
 'Com_age2': 'dummy expansion of a shipped covariate',
 'Com_age3': 'dummy expansion of a shipped covariate',
 'Com_age4': 'dummy expansion of a shipped covariate',
 'Com_age5': 'dummy expansion of a shipped covariate',
 'Com_size1': 'dummy expansion of a shipped covariate',
 'Com_size2': 'dummy expansion of a shipped covariate',
 'Com_size3': 'dummy expansion of a shipped covariate',
 'Com_size4': 'dummy expansion of a shipped covariate',
 'Com_size5': 'dummy expansion of a shipped covariate',
 'Com_rev1': 'dummy expansion of a shipped covariate',
 'Com_rev2': 'dummy expansion of a shipped covariate',
 'Com_rev3': 'dummy expansion of a shipped covariate',
 'Com_rev4': 'dummy expansion of a shipped covariate',
 'Com_rev5': 'dummy expansion of a shipped covariate',
 'Com_lo1': 'dummy expansion of a shipped covariate',
 'Com_lo2': 'dummy expansion of a shipped covariate',
 'Com_lo3': 'dummy expansion of a shipped covariate',
 'Com_lo4': 'dummy expansion of a shipped covariate',
 'Com_lo5': 'dummy expansion of a shipped covariate',
 'Com_lo6': 'dummy expansion of a shipped covariate',
 'Bussi_type1': 'dummy expansion of a shipped covariate',
 'GOSM': 'composite',
 'GIC': 'composite',
 'GOMC': 'composite',
 'GDC': 'composite',
 'IC': 'composite',
 'GC': 'composite',
 'IOE': 'composite',
 'KC': 'composite',
 'OC': 'composite',
 'GPI': 'composite',
 'GPRI': 'composite',
 'GI': 'composite',
 'FNP': 'composite',
 'ENP': 'composite',
 'SCP': 'composite',
 'SP': 'composite',
 'OA': 'composite',
 'Com_lo': 'company location (geographic, dropped)'}
# long panels: prep() returns one row per person x wave in column "wave"; tables listed here keep the wave column,
# the rest use wave == WAVE_BASE rows only
WAVE_TABLES = set()
WAVE_BASE = 1


def load(content):
    return pd.read_excel(io.BytesIO(content), sheet_name='Dissertation Data (Changed 2)', header=0)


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
