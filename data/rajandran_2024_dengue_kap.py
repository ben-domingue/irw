#!/usr/bin/env python3
# Source: https://doi.org/10.7910/DVN/NZHDQX
# DOI: 10.7910/DVN/NZHDQX (data)
#   Rajandran R (2024). results of Knowledge, Attitude and Practises of PPR Sri Pantai on Dengue (July 2024) [Data set].
#   Harvard Dataverse.
# License: CC0 1.0 (Dataverse dataset licence)
# Data: "Results + transformation of data.sav" (Dataverse format=original): 220 residents of the PPR Sri Pantai public
#   housing estate (Kuala Lumpur). The .sav variable labels carry every question and the value labels the codes:
#   practice items PQ1-10 (0 = No, 1 = Yes), knowledge KQ1-10 (0 = No, 1 = Yes, 2 = Not sure), attitude A1-10
#   (1 = Strongly disagree .. 5 = Strongly agree).
# Tables, item = the deposit's code: _dengue_attitude (A1-10, 1-5) and _dengue_practice (PQ1-10, 0/1). The knowledge
#   items are not carried: the deposit gives no answer key, and its transformed KQT/TP columns and totals are not
#   documented.
# Covariates (value labels): cov_gender, cov_age (years; includes respondents under 18 as recorded), cov_race,
#   cov_marital. Block number (blk_no) is dropped under the geographic rule; education, work, income and family size
#   codes are not carried.
# Screens: no timestamp; no whole-row duplicates. The companion PPR Seri Cempaka deposit (Dataverse YPHKGP) carries
#   phone numbers and birthdays and is not built; this deposit carries neither.
# PII: none in this file.
# Item text: in the .sav variable labels (English); not shipped this batch.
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
URL = 'https://dataverse.harvard.edu/api/access/datafile/10408070?format=original'
N_ROWS = 220
EXPECTED_DUP_ROWS = 0
ID_COL = None
WAVE_COL = None
COVS = {'Age': 'cov_age', 'Gender': 'cov_gender', 'Married': 'cov_marital', 'Race': 'cov_race'}
COV_MAPS = {'cov_gender': {0: 'male', 1: 'female'}, 'cov_race': {0: 'melayu', 1: 'cina', 2: 'india', 3: 'orang_mamak'}}
BLOCKS = {'rajandran_2024_dengue_attitude': ['A1', 'A2', 'A3', 'A4', 'A5', 'A6', 'A7', 'A8', 'A9', 'A10'],
 'rajandran_2024_dengue_practice': ['PQ1', 'PQ2', 'PQ3', 'PQ4', 'PQ5', 'PQ6', 'PQ7', 'PQ8', 'PQ9', 'PQ10']}
# (lo, hi) response range per table
RANGES = {'rajandran_2024_dengue_attitude': (1, 5), 'rajandran_2024_dengue_practice': (0, 1)}
# source columns deliberately not shipped, with the reason
NOT_CARRIED = {'Dengue_inf': 'knowledge item without key / transformed or total / code',
 'Income': 'knowledge item without key / transformed or total / code',
 'KQ1': 'knowledge item without key / transformed or total / code',
 'KQ10': 'knowledge item without key / transformed or total / code',
 'KQ2': 'knowledge item without key / transformed or total / code',
 'KQ3': 'knowledge item without key / transformed or total / code',
 'KQ4': 'knowledge item without key / transformed or total / code',
 'KQ5': 'knowledge item without key / transformed or total / code',
 'KQ6': 'knowledge item without key / transformed or total / code',
 'KQ7': 'knowledge item without key / transformed or total / code',
 'KQ8': 'knowledge item without key / transformed or total / code',
 'KQ9': 'knowledge item without key / transformed or total / code',
 'KQT1': 'knowledge item without key / transformed or total / code',
 'KQT10': 'knowledge item without key / transformed or total / code',
 'KQT2': 'knowledge item without key / transformed or total / code',
 'KQT3': 'knowledge item without key / transformed or total / code',
 'KQT4': 'knowledge item without key / transformed or total / code',
 'KQT5': 'knowledge item without key / transformed or total / code',
 'KQT6': 'knowledge item without key / transformed or total / code',
 'KQT7': 'knowledge item without key / transformed or total / code',
 'KQT8': 'knowledge item without key / transformed or total / code',
 'KQT9': 'knowledge item without key / transformed or total / code',
 'LK': 'knowledge item without key / transformed or total / code',
 'LP': 'knowledge item without key / transformed or total / code',
 'No_Fam': 'knowledge item without key / transformed or total / code',
 'OK': 'knowledge item without key / transformed or total / code',
 'OP': 'knowledge item without key / transformed or total / code',
 'ROR': 'knowledge item without key / transformed or total / code',
 'School': 'knowledge item without key / transformed or total / code',
 'TA': 'knowledge item without key / transformed or total / code',
 'TE': 'knowledge item without key / transformed or total / code',
 'TI': 'knowledge item without key / transformed or total / code',
 'TP1': 'knowledge item without key / transformed or total / code',
 'TP10': 'knowledge item without key / transformed or total / code',
 'TP2': 'knowledge item without key / transformed or total / code',
 'TP3': 'knowledge item without key / transformed or total / code',
 'TP4': 'knowledge item without key / transformed or total / code',
 'TP5': 'knowledge item without key / transformed or total / code',
 'TP6': 'knowledge item without key / transformed or total / code',
 'TP7': 'knowledge item without key / transformed or total / code',
 'TP8': 'knowledge item without key / transformed or total / code',
 'TP9': 'knowledge item without key / transformed or total / code',
 'TW': 'knowledge item without key / transformed or total / code',
 'Work': 'knowledge item without key / transformed or total / code',
 'blk_no': 'block number, geographic, dropped by rule'}

def load(content):
    import tempfile
    import pyreadstat
    with tempfile.NamedTemporaryFile(suffix=".sav") as f:
        f.write(content)
        f.flush()
        d, _ = pyreadstat.read_sav(f.name)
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
