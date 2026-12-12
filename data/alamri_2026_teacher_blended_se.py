#!/usr/bin/env python3
# Source: https://data.mendeley.com/datasets/vmmnrkzvpv
# DOI: 10.17632/vmmnrkzvpv.1 (data)
#   Alamri H (2026). K-12 Teachers’ Self-Efficacy to Teach Through Blended Learning [Data set]. Mendeley Data. https://doi.org/10.17632/vmmnrkzvpv.1
# License: CC BY 4.0 (Mendeley Data record)
# Data: TSE_AfterCode.sav, 415 teachers, 1-5. Construct names from the record description and the .sav variable
#   names (self-efficacy sub-scales, outcome expectancy, satisfaction, intention, seven TPACK components).
# Covariates: sex, age band, experience band, teaching stage, teaches via BL, major, perceived effectiveness, training (deposited codes; no labels in the .sav, see covariate_labels/manual.csv; major undocumented).
# Screens: 3 whole-row duplicates over items + covariates: six straightliners (one value on every item); kept, pinned.
# PII: none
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
URL = 'https://data.mendeley.com/public-api/zip/vmmnrkzvpv/download/1'
# member of the deposit zip read (None: URL is the file itself)
ZIP_MEMBER = 'K-12 Teachers’ Self-Efficacy to Teach Through Blen/TSE_AfterCode.sav'
N_ROWS = 415
# whole-row duplicates over items + covariate sources, each examined (see header)
EXPECTED_DUP_ROWS = 3
ID_COL = 'ID'
COVS = {'Sex': 'cov_sex',
 'Age': 'cov_age_band',
 'Experience': 'cov_experience_band',
 'TeachingStages': 'cov_teaching_stage',
 'TeachingBL': 'cov_teaching_bl',
 'Major': 'cov_major',
 'Effectiveness': 'cov_bl_effectiveness',
 'Training': 'cov_bl_training'}
COV_MAPS = {}
RENAME = {}
BLOCKS = {'alamri_2026_self_efficacy_bl': ['SE1', 'SE2', 'SE3'],
 'alamri_2026_se_motivation': ['SEMotivation1', 'SEMotivation2', 'SEMotivation3'],
 'alamri_2026_se_engagement': ['SEEngag1', 'SEEngag2', 'SEEngag3', 'SEEngag4'],
 'alamri_2026_se_disciplinary': ['SEDisciplinary1', 'SEDisciplinary2', 'SEDisciplinary3', 'SEDisciplinary4'],
 'alamri_2026_outcome_expectancy': ['SEExpectancy1',
                                    'SEExpectancy2',
                                    'SEExpectancy3',
                                    'SEExpectancy4',
                                    'SEExpectancy5'],
 'alamri_2026_satisfaction': ['Satisfaction1', 'Satisfaction2', 'Satisfaction3', 'Satisfaction4'],
 'alamri_2026_intention': ['Intention1', 'Intention2', 'Intention3', 'Intention4'],
 'alamri_2026_tk': ['TK1', 'TK2', 'TK3', 'TK4', 'TK5', 'TK6', 'TK7'],
 'alamri_2026_ck': ['CK1', 'CK2', 'CK3', 'CK4'],
 'alamri_2026_pk': ['PK1', 'PK2', 'PK3', 'PK4', 'PK5', 'PK6'],
 'alamri_2026_pck': ['PCK1', 'PCK2', 'PCK3'],
 'alamri_2026_tck': ['TCK1', 'TCK2', 'TCK3'],
 'alamri_2026_tpk': ['TPK1', 'TPK2', 'TPK3', 'TPK4', 'TPK5'],
 'alamri_2026_tpck': ['TPCK1', 'TPCK2', 'TPCK3', 'TPCK4', 'TPCK5']}
# (lo, hi) response range per table
RANGES = {'alamri_2026_self_efficacy_bl': (1, 5),
 'alamri_2026_se_motivation': (1, 5),
 'alamri_2026_se_engagement': (1, 5),
 'alamri_2026_se_disciplinary': (1, 5),
 'alamri_2026_outcome_expectancy': (1, 5),
 'alamri_2026_satisfaction': (1, 5),
 'alamri_2026_intention': (1, 5),
 'alamri_2026_tk': (1, 5),
 'alamri_2026_ck': (1, 5),
 'alamri_2026_pk': (1, 5),
 'alamri_2026_pck': (1, 5),
 'alamri_2026_tck': (1, 5),
 'alamri_2026_tpk': (1, 5),
 'alamri_2026_tpck': (1, 5)}
# values set to missing per table (documented sentinel / out-of-range codes)
DROP_VALUES = {}
# source columns deliberately not shipped, with the reason
NOT_CARRIED = {'TSE': 'composite',
 'SEMotivation': 'composite',
 'SEEngag': 'composite',
 'SEDisciplinary': 'composite',
 'SEExpectancy': 'composite',
 'Satisfaction': 'composite',
 'Intention': 'composite',
 'SEWhole': 'composite',
 'TK': 'composite',
 'CK': 'composite',
 'PK': 'composite',
 'PCK': 'composite',
 'TCK': 'composite',
 'TPK': 'composite',
 'TPCK': 'composite',
 'TPACK': 'composite',
 'ALL_TPCK': 'composite'}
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
