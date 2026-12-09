#!/usr/bin/env python3
# Source: https://zenodo.org/records/22705758
# DOI: 10.5281/zenodo.22705758 (data)
#   Adediji S, Obakin O, Bello MR (2026). INCLUSIVE SCHOOL DESIGN AND STUDENT WELL-BEING OUTCOMES: EVIDENCE FROM INCLUSIVE SCHOOLS IN SOUTH WEST, NIGERIA, 2026 [Data set]. Zenodo. https://doi.org/10.5281/zenodo.22705758
# License: CC BY 4.0 (Zenodo record)
# Data: 'Inclusive school in south west Nigeria SURVEY DATA.csv', 169 responses (Google Forms, 24 Nov - 5 Dec 2025);
#   the column headers carry the English statements, answered with text labels (coded 1-5 here).
# Covariates: gender, age band, school level.
# Screens: 1 whole-row duplicate over items + covariates (an all-4 pair, same gender, age band and level); kept, pinned.
# PII: special-education-needs free text (short clinical text) and parent-occupation free text dropped.
# Item text: not shipped -- cheap later: the CSV headers are the English statements.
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
URL = 'https://zenodo.org/api/records/22705758/files/Inclusive%20school%20in%20south%20west%20Nigeria%20SURVEY%20DATA.csv/content'
# member of the deposit zip read (None: URL is the file itself)
ZIP_MEMBER = None
N_ROWS = 169
# whole-row duplicates over items + covariate sources, each examined (see header)
EXPECTED_DUP_ROWS = 1
ID_COL = None
COVS = {'gender': 'cov_gender', 'age_band': 'cov_age_band', 'level': 'cov_school_level'}
COV_MAPS = {'cov_gender': {'Male': 'male', 'Female': 'female'},
 'cov_age_band': {'0-10': '0_10', '11-18': '11_18', '19+': '19_plus'},
 'cov_school_level': {'Primary': 'primary', 'Secondary': 'secondary', 'Tertiary': 'tertiary'}}
RENAME = {}
BLOCKS = {'adediji_2026_inclusive_school': ['q01',
                                   'q02',
                                   'q03',
                                   'q04',
                                   'q05',
                                   'q06',
                                   'q07',
                                   'q08',
                                   'q09',
                                   'q10',
                                   'q11',
                                   'q12',
                                   'q13',
                                   'q14',
                                   'q15',
                                   'q16',
                                   'q17',
                                   'q18',
                                   'q19',
                                   'q20']}
# (lo, hi) response range per table
RANGES = {'adediji_2026_inclusive_school': (1, 5)}
# values set to missing per table (documented sentinel / out-of-range codes)
DROP_VALUES = {}
# source columns deliberately not shipped, with the reason
NOT_CARRIED = {}
# long panels: prep() returns one row per person x wave in column "wave"; tables listed here keep the wave column,
# the rest use wave == WAVE_BASE rows only
WAVE_TABLES = set()
WAVE_BASE = 1


def load(content):
    return pd.read_csv(io.BytesIO(content), header=0, **{})


def slug(v):
    """lower-case snake form of a text covariate value"""
    return v if pd.isna(v) else re.sub(r"[^0-9a-z]+", "_", str(v).strip().lower()).strip("_")


LIK = {"strongly disagree": 1, "disagree": 2, "neutral": 3, "agree": 4, "strongly agree": 5}


def prep(d):
    """The 20 statement columns (7-26, English wording in the headers) are renamed q01-q20 by position and their text
    labels (case varies) coded 1-5. Not carried: timestamp, special-needs free text (short clinical text, dropped),
    parents' occupation free text, living situation."""
    st = list(d.columns[7:27])
    assert st[0].startswith("I enjoy being in classrooms") and st[-1].startswith("The activities my teacher")
    for i, c in enumerate(st, 1):
        v = d[c].map(lambda s: s.strip().lower() if isinstance(s, str) else s)
        assert set(v.dropna()) <= set(LIK), (c, set(v.dropna()) - set(LIK))
        d[f"q{i:02d}"] = v.map(LIK)
    d["gender"] = d["Gender"]
    d["age_band"] = d["Age"]
    d["level"] = d["Grade/Class/Level"]
    return d[["gender", "age_band", "level"] + [f"q{i:02d}" for i in range(1, 21)]]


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
