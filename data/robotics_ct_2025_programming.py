#!/usr/bin/env python3
# Source: https://data.mendeley.com/datasets/y7x39rvrwm
# DOI: 10.17632/y7x39rvrwm.3 (data)
#   1 R (2025). Dataset :Computational thinking related in educational robotic-supported programming activities [Data set]. Mendeley Data. https://doi.org/10.17632/y7x39rvrwm.3
# License: CC BY 4.0 (Mendeley Data record)
# Data: the 'Data used' workbook, 339 students, 47 Likert items 1-5. Constructs from the record description
#   (computational thinking, cognitive engagement, task-technology fit, perceived usefulness and ease of use, learning
#   motivation, cognitive load). The Python test is in the deposit only as a score (PK) and is not shipped.
# Cleaning: one cell CTB1 = 2.68 (every other value an integer 1-5) set missing; it is a non-integer fill value.
# Screens: 1 whole-row duplicate: rows 314/315 (adjacent) identical over the 47 items; one pair in 339, kept, pinned.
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
URL = 'https://data.mendeley.com/public-api/zip/y7x39rvrwm/download/3'
# member of the deposit zip read (None: URL is the file itself)
ZIP_MEMBER = 'Dataset Computational thinking related in educatio/Data used for PLS-SEM analysis.sav'
N_ROWS = 339
# whole-row duplicates over items + covariate sources, each examined (see header)
EXPECTED_DUP_ROWS = 1
ID_COL = None
COVS = {}
COV_MAPS = {}
RENAME = {}
BLOCKS = {'robotics_ct_2025_computational_thinking': ['CTA1',
                                             'CTA2',
                                             'CTA3',
                                             'CTB1',
                                             'CTB2',
                                             'CTB3',
                                             'CTC1',
                                             'CTC2',
                                             'CTC3',
                                             'CTD1',
                                             'CTD2',
                                             'CTD3',
                                             'CTE1',
                                             'CTE2',
                                             'CTE3',
                                             'CTE4'],
 'robotics_ct_2025_cognitive_engagement': ['CE1', 'CE2', 'CE3', 'CE4', 'CE5', 'CE6', 'CE7', 'CE8'],
 'robotics_ct_2025_task_technology_fit': ['TTF1', 'TTF2', 'TTF3'],
 'robotics_ct_2025_perceived_usefulness': ['PU1', 'PU2', 'PU3'],
 'robotics_ct_2025_perceived_ease_of_use': ['PEU1', 'PEU2', 'PEU3', 'PEU4'],
 'robotics_ct_2025_learning_motivation': ['LMA1', 'LMA2', 'LMA3', 'LMB1', 'LMB2', 'LMB3'],
 'robotics_ct_2025_cognitive_load': ['CLA1', 'CLA2', 'CLA3', 'CLA4', 'CLB1', 'CLB2', 'CLB3']}
# (lo, hi) response range per table
RANGES = {'robotics_ct_2025_computational_thinking': (1, 5),
 'robotics_ct_2025_cognitive_engagement': (1, 5),
 'robotics_ct_2025_task_technology_fit': (1, 5),
 'robotics_ct_2025_perceived_usefulness': (1, 5),
 'robotics_ct_2025_perceived_ease_of_use': (1, 5),
 'robotics_ct_2025_learning_motivation': (1, 5),
 'robotics_ct_2025_cognitive_load': (1, 5)}
# values set to missing per table (documented sentinel / out-of-range codes)
DROP_VALUES = {'robotics_ct_2025_computational_thinking': [2.68]}
# source columns deliberately not shipped, with the reason
NOT_CARRIED = {'PK': 'Python test score or standardized factor score',
 'CL1sc': 'Python test score or standardized factor score',
 'CL2sc': 'Python test score or standardized factor score',
 'CT1sc': 'Python test score or standardized factor score',
 'CT2sc': 'Python test score or standardized factor score',
 'CT4sc': 'Python test score or standardized factor score',
 'ct3sc': 'Python test score or standardized factor score',
 'ct5sc': 'Python test score or standardized factor score',
 'LM1sc': 'Python test score or standardized factor score',
 'LM2sc': 'Python test score or standardized factor score',
 'PKP': 'Python test score or standardized factor score'}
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
