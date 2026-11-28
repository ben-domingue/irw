#!/usr/bin/env python3
# Source: https://figshare.com/articles/dataset/33389611
# DOI: 10.6084/m9.figshare.33389611 (data)
#   Bahida H, Chakra R, Aarab F, Id Boufakir A, Ziky R, Tikouk J, Aitboutaib M (2026). From Acceptance to Use: Human
#   Factors Shaping Mobile Banking Interaction in Morocco Through an Extended UTAUT Framework [Data set]. figshare.
# License: CC BY 4.0 (figshare record)
# Data: Supplementary_Data_S1_Anonymized_MBanking_Dataset.xlsx, Feuil1: 585 Moroccan mobile-banking users (June-
#   December 2024), French codes, all 1-5. The record names functional, effort-related, social, enabling, trust and
#   crisis-related factors, future engagement and self-reported use.
# Tables, item = the deposit's code: _performance_expectancy (PA1-6), _effort_expectancy (EA1-6), _social_influence
#   (IS11, IS2-6; the first item's code is "IS11" as deposited), _trust (TRUST1-6), _use_intention (IU1-6),
#   _use_behavior (CUA1-5, self-reported use). PC and CF are the enabling and crisis-related blocks, but the deposit
#   does not say which is which, so _pc and _cf keep the codes.
# Covariates: none carried (Genre, Age and Niveau d'etude are unlabelled codes).
# Screens: no timestamp; no whole-row duplicates.
# PII: none.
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
URL = 'https://ndownloader.figshare.com/files/68036458'
N_ROWS = 585
EXPECTED_DUP_ROWS = 0
ID_COL = None
WAVE_COL = None
COVS = {}
COV_MAPS = {}
BLOCKS = {'bahida_2026_performance_expectancy': ['PA1', 'PA2', 'PA3', 'PA4', 'PA5', 'PA6'],
 'bahida_2026_effort_expectancy': ['EA1', 'EA2', 'EA3', 'EA4', 'EA5', 'EA6'],
 'bahida_2026_social_influence': ['IS11', 'IS2', 'IS3', 'IS4', 'IS5', 'IS6'],
 'bahida_2026_trust': ['TRUST1', 'TRUST2', 'TRUST3', 'TRUST4', 'TRUST5', 'TRUST6'],
 'bahida_2026_pc': ['PC1', 'PC2', 'PC3', 'PC4', 'PC5', 'PC6'],
 'bahida_2026_cf': ['CF1', 'CF2', 'CF3', 'CF4', 'CF5', 'CF6'],
 'bahida_2026_use_intention': ['IU1', 'IU2', 'IU3', 'IU4', 'IU5', 'IU6'],
 'bahida_2026_use_behavior': ['CUA1', 'CUA2', 'CUA3', 'CUA4', 'CUA5']}
# (lo, hi) response range per table
RANGES = {'bahida_2026_performance_expectancy': (1, 5),
 'bahida_2026_effort_expectancy': (1, 5),
 'bahida_2026_social_influence': (1, 5),
 'bahida_2026_trust': (1, 5),
 'bahida_2026_pc': (1, 5),
 'bahida_2026_cf': (1, 5),
 'bahida_2026_use_intention': (1, 5),
 'bahida_2026_use_behavior': (1, 5)}
# source columns deliberately not shipped, with the reason
NOT_CARRIED = {'Age': 'unlabelled demographic code',
 'Genre': 'unlabelled demographic code',
 "Niveau d'étude": 'unlabelled demographic code'}

def load(content):
    d = pd.read_excel(io.BytesIO(content))
    d.columns = [str(c).strip() for c in d.columns]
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
