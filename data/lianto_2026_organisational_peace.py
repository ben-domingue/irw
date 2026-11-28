#!/usr/bin/env python3
# Source: https://figshare.com/articles/dataset/32737683
# DOI: 10.6084/m9.figshare.32737683.v2 (data)
#   Lianto L (2026). Dataset: Not All Peace Is Equal: Distinguishing Organisational Co-Existential Peace and Just
#   Relational Peace [Data set]. figshare.
# License: CC BY 4.0 (figshare record)
# Data: Dataset_563_for_WarpPLS.xlsx, sheet Data_Final_WarpPLS: 563 employees after the depositor's screening
#   (straight-line and acquiescence patterns removed, Mahalanobis outliers removed, per the record), so ID runs to
#   659. No codebook or anchors; every response is within 1-7, so 1-7 (seven-point).
# Tables, item = the deposit's code: _co_existential_peace (OCP1-6) and _just_relational_peace (JRP1-6), the two
#   constructs the title names; _voice_behaviour (VB1-6) and _employee_engagement (EE1-6), the record's own subject
#   tags ("voice behaviour", "employee engagement") read against the two remaining codes.
# Covariates: none in the file.
# Screens: no timestamp column. 3 rows repeat another's full 24-item pattern: IDs 42/446/561 and 87/401, each an
#   OCP block near 1 then every other item at 7, IDs far apart; kept as respondents. Pinned below. The deposit is
#   screened data (straight-line patterns removed by the depositor).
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
URL = 'https://ndownloader.figshare.com/files/67348866'
N_ROWS = 563
EXPECTED_DUP_ROWS = 3
ID_COL = 'ID'
WAVE_COL = None
COVS = {}
COV_MAPS = {}
BLOCKS = {'lianto_2026_co_existential_peace': ['OCP1', 'OCP2', 'OCP3', 'OCP4', 'OCP5', 'OCP6'],
 'lianto_2026_just_relational_peace': ['JRP1', 'JRP2', 'JRP3', 'JRP4', 'JRP5', 'JRP6'],
 'lianto_2026_voice_behaviour': ['VB1', 'VB2', 'VB3', 'VB4', 'VB5', 'VB6'],
 'lianto_2026_employee_engagement': ['EE1', 'EE2', 'EE3', 'EE4', 'EE5', 'EE6']}
# (lo, hi) response range per table
RANGES = {'lianto_2026_co_existential_peace': (1, 7),
 'lianto_2026_just_relational_peace': (1, 7),
 'lianto_2026_voice_behaviour': (1, 7),
 'lianto_2026_employee_engagement': (1, 7)}
# source columns deliberately not shipped, with the reason
NOT_CARRIED = {}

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
