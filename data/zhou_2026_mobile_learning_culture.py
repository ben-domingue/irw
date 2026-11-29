#!/usr/bin/env python3
# Source: https://figshare.com/articles/dataset/33829642
# DOI: 10.6084/m9.figshare.33829642 (data)
#   Zhou T (2026). Gamification and AI in Mobile Learning: Improving Chinese Cultural Understanding through Digital
#   Applications [Data set]. figshare.
# License: CC BY 4.0 (figshare record)
# Data: m-learning-Data.xlsx, Sheet1: 140 mobile-learning users in Beijing, Shanghai and Guangzhou; six five-item
#   blocks (IMC, ALA, GME, VRAR, SLF, MCCE), all 1-5 as observed; the record gives no anchors. Its description expands
#   five codes -- interactive multimedia content (IMC), adaptive learning algorithms (ALA), gamification elements
#   (GME), Virtual Reality & Augmented Reality (VR/AR), social learning features (SLF) -- and names the outcome
#   "m-learning in Chinese cultural education", whose initials MCCE is read as.
# Tables, item = the deposit's code: _interactive_multimedia, _adaptive_learning, _gamification, _vr_ar,
#   _social_learning, _cultural_education.
# Covariates: cov_age_group, cov_gender, cov_education, cov_occupation, cov_ml_experience, cov_usage_frequency (as
#   labelled). Region (three cities) is dropped under the geographic rule.
# Screens: no timestamp column; no whole-row duplicates and no duplicate item patterns.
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
URL = 'https://ndownloader.figshare.com/files/68682730'
N_ROWS = 140
EXPECTED_DUP_ROWS = 0
ID_COL = 'ID'
WAVE_COL = None
COVS = {'Age Group': 'cov_age_group',
 'Education': 'cov_education',
 'Gender': 'cov_gender',
 'Mobile Learning Experience': 'cov_ml_experience',
 'Occupation': 'cov_occupation',
 'Usage Frequency': 'cov_usage_frequency'}
COV_MAPS = {}
BLOCKS = {'zhou_2026_interactive_multimedia': ['IMC1', 'IMC2', 'IMC3', 'IMC4', 'IMC5'],
 'zhou_2026_adaptive_learning': ['ALA1', 'ALA2', 'ALA3', 'ALA4', 'ALA5'],
 'zhou_2026_gamification': ['GME1', 'GME2', 'GME3', 'GME4', 'GME5'],
 'zhou_2026_vr_ar': ['VRAR1', 'VRAR2', 'VRAR3', 'VRAR4', 'VRAR5'],
 'zhou_2026_social_learning': ['SLF1', 'SLF2', 'SLF3', 'SLF4', 'SLF5'],
 'zhou_2026_cultural_education': ['MCCE1', 'MCCE2', 'MCCE3', 'MCCE4', 'MCCE5']}
# (lo, hi) response range per table
RANGES = {'zhou_2026_interactive_multimedia': (1, 5),
 'zhou_2026_adaptive_learning': (1, 5),
 'zhou_2026_gamification': (1, 5),
 'zhou_2026_vr_ar': (1, 5),
 'zhou_2026_social_learning': (1, 5),
 'zhou_2026_cultural_education': (1, 5)}
# source columns deliberately not shipped, with the reason
NOT_CARRIED = {'Region': 'geographic, dropped by rule'}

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
