#!/usr/bin/env python3
# Source: https://zenodo.org/records/4468613
# DOI: 10.5281/zenodo.4468613 (data)
#   Camic PM, Strohmaier S, Hulbert S, Brotherhood EV, Crutch SJ, Harding E (2021). Canterbury Wellbeing Scales (CWS) raw dataset [Data set]. Zenodo. https://doi.org/10.5281/zenodo.4468613
# License: CC BY 4.0 (Zenodo record)
# Data: 'CWS PwD raw dataset' sheet, 201 participants; five 0-100 visual-analogue scales (interest, confidence,
#   optimism, happiness, wellness) before (wave 1) and after (wave 2) one session. Responses are the 0-100 VAS readings
#   as deposited (integers).
# Not carried: type of dementia and years since diagnosis (short clinical free text), composite and change scores
#   (dropped before prep by construction: prep keeps only the listed columns).
# Covariates: carer present, age, gender, session type, co-created, sessions attended, venue type (Location: museum, choir, gallery ...).
# Screens: 9 duplicate person-wave rows over the five scales + covariates, every one at 100 on all five scales (ceiling)
#   with the same session covariates; kept, pinned.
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
URL = 'https://zenodo.org/api/records/4468613/files/Canterbury%20Wellbeing%20Scales%20raw%20dataset.xlsx/content'
# member of the deposit zip read (None: URL is the file itself)
ZIP_MEMBER = None
N_ROWS = 402
# whole-row duplicates over items + covariate sources, each examined (see header)
EXPECTED_DUP_ROWS = 9
ID_COL = 'pid'
COVS = {'Carer present': 'cov_carer_present',
 'age': 'cov_age',
 'Gender': 'cov_gender',
 'Session type': 'cov_session_type',
 'Co-created': 'cov_co_created',
 'Total number of sessions attended': 'cov_sessions_attended',
 'Location': 'cov_venue_type'}
COV_MAPS = {}
RENAME = {}
BLOCKS = {'camic_2021_cws': ['cws_interested', 'cws_confident', 'cws_optimistic', 'cws_happy', 'cws_wellness']}
# (lo, hi) response range per table
RANGES = {'camic_2021_cws': (0, 100)}
# values set to missing per table (documented sentinel / out-of-range codes)
DROP_VALUES = {}
# source columns deliberately not shipped, with the reason
NOT_CARRIED = {}
# long panels: prep() returns one row per person x wave in column "wave"; tables listed here keep the wave column,
# the rest use wave == WAVE_BASE rows only
WAVE_TABLES = {'camic_2021_cws'}
WAVE_BASE = 1


def load(content):
    return pd.read_excel(io.BytesIO(content), sheet_name=0, header=0)


def slug(v):
    """lower-case snake form of a text covariate value"""
    return v if pd.isna(v) else re.sub(r"[^0-9a-z]+", "_", str(v).strip().lower()).strip("_")


SCALES = {"Interest": "cws_interested", "Confidence": "cws_confident", "Optimism": "cws_optimistic", "Happy": "cws_happy", "Well": "cws_wellness"}


def prep(d):
    """one row per participant x wave (wave 1 = pre, 2 = post); CWS columns '<Scale> pre' / '<Scale> post|Post'"""
    d = d.rename(columns=lambda c: str(c).strip())
    d["pid"] = range(1, len(d) + 1)
    covs = ["pid", "Carer present", "age", "Gender", "Session type", "Co-created", "Total number of sessions attended", "Location"]
    rows = []
    for w, tag in [(1, "pre"), (2, "post")]:
        x = d[covs].copy()
        x["wave"] = w
        for s, code in SCALES.items():
            col = [c for c in d.columns if c.lower() == f"{s.lower()} {tag}"]
            assert len(col) == 1, (s, tag, col)
            x[code] = d[col[0]]
        rows.append(x)
    return pd.concat(rows, ignore_index=True)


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
