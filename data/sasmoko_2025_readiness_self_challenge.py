#!/usr/bin/env python3
# Source: https://zenodo.org/records/15293768
# DOI: 10.5281/zenodo.15293768 (data)
#   Sasmoko, Anandi Lintang U (2025). AI and Gamification in Elementary Education: A Survey Readiness to Change and
#   Self-Challenge in Indonesia [Data set]. Zenodo.
# License: CC BY 4.0 (Zenodo record metadata)
# Data: the deposit's one CSV (an export of the workbook's "Data Sample" sheet): two blank rows, then three header rows
#   (construct group, dimension, item code), then 247 Indonesian elementary-school teachers numbered R1..R265 (gaps
#   as deposited). Ten dimensions of two items each, X1.1..X10.2, grouped under two constructs: Readiness to Change
#   (discrepancy, appropriateness, efficacy, principal support, valence; X1-X5) and Self Challenge (self management,
#   resilience, AI literacy, professional development, self-efficacy; X6-X10). No anchors; every response is within 1-5.
# Tables, item = the deposit's code: _readiness_to_change (X1.1-X5.2) and _self_challenge (X6.1-X10.2), one per group
#   header, since a two-item dimension table would be too thin to be useful on its own.
# Covariates: none in the file.
# Screens: no timestamp column. Responses are concentrated at 4-5: 70 of 247 teachers straightline (all 4s or all
#   5s), which accounts for the 72 rows that repeat another's answers (the other two groups are all 5s but one 4);
#   no varied pattern recurs. Pinned below.
# PII: none (R-numbers only).
# Item text: not shipped -- dimension names only.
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
URL = 'https://zenodo.org/api/records/15293768/files/Raw%20Data%20-%20AI%20and%20Gamification%20in%20Elementary%20Education_%20A%20Survey%20Readiness%20to%20Change%20and%20Self-Challenge%20in%20Indonesia.xlsx%20-%20Data%20Sample.csv/content'
N_ROWS = 247
EXPECTED_DUP_ROWS = 72
ID_COL = 'Respondent'
WAVE_COL = None
COVS = {}
COV_MAPS = {}
BLOCKS = {'sasmoko_2025_readiness_to_change': ['X1.1',
                                      'X1.2',
                                      'X2.1',
                                      'X2.2',
                                      'X3.1',
                                      'X3.2',
                                      'X4.1',
                                      'X4.2',
                                      'X5.1',
                                      'X5.2'],
 'sasmoko_2025_self_challenge': ['X6.1',
                                 'X6.2',
                                 'X7.1',
                                 'X7.2',
                                 'X8.1',
                                 'X8.2',
                                 'X9.1',
                                 'X9.2',
                                 'X10.1',
                                 'X10.2']}
# (lo, hi) response range per table
RANGES = {'sasmoko_2025_readiness_to_change': (1, 5), 'sasmoko_2025_self_challenge': (1, 5)}
# source columns deliberately not shipped, with the reason
NOT_CARRIED = {}

def load(content):
    raw = pd.read_csv(io.BytesIO(content), header=None, dtype=str)
    assert str(raw.iat[2, 0]).strip() == "Respondent", raw.iat[2, 0]
    cols = ["Respondent"] + [str(c).strip() for c in raw.iloc[4, 1:]]
    d = raw.iloc[5:].reset_index(drop=True)
    d.columns = cols
    d = d.dropna(how="all")
    d["Respondent"] = d["Respondent"].str.strip()
    assert d["Respondent"].str.fullmatch(r"R\d+").all()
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
