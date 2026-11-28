#!/usr/bin/env python3
# Source: https://zenodo.org/records/18211257
# DOI: 10.5281/zenodo.18211257 (data)
#   Charnila D (2026). Survey Data on Women's Empowerment and Mobile Banking Engagement in Rural Indonesia [Data set].
#   Zenodo.
# License: CC BY 4.0 (Zenodo record metadata)
# Data: "Respondent Data.xlsx", sheet DATA: 420 rural Indonesian women, items coded by construct (ATT, SN, PBC, PWE,
#   BI, CU, DFI; five items each). No codebook or anchors in the deposit; every response is within 1-5, so 1-5.
# Paper: Charnila D, Winjaniatun SN, Rinawati Simanjuntak E (2026). The role of women's perceived empowerment in
#   sustaining mobile banking engagement: Evidence from rural Indonesia. doi:10.18488/29.v13i1.4782. Its measurement
#   table lists ATT1-5 "Attitude toward technology", SN, PBC, PWE "Perceived women's empowerment", BI, CU "Continuous
#   usage" and DFI "Digital financial inclusion", five items each, matching the deposit's codes.
# Tables, item = the deposit's code, constructs as the paper names them: _attitude, _subjective_norm,
#   _behavioral_control, _women_empowerment, _behavioral_intention, _continuous_usage, _digital_fin_inclusion.
# Covariates: none in the file.
# Screens: no timestamp column; 3 rows repeat another's item pattern (NO 33/407 and 45/52/87), each all 5s
#   but one or two 4s, read as respondents rather than copies. Pinned below.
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
URL = 'https://zenodo.org/api/records/18211257/files/Respondent%20Data.xlsx/content'
N_ROWS = 420
EXPECTED_DUP_ROWS = 3
ID_COL = 'NO'
WAVE_COL = None
COVS = {}
COV_MAPS = {}
BLOCKS = {'charnila_2026_attitude': ['ATT1', 'ATT2', 'ATT3', 'ATT4', 'ATT5'],
 'charnila_2026_subjective_norm': ['SN1', 'SN2', 'SN3', 'SN4', 'SN5'],
 'charnila_2026_behavioral_control': ['PBC1', 'PBC2', 'PBC3', 'PBC4', 'PBC5'],
 'charnila_2026_women_empowerment': ['PWE1', 'PWE2', 'PWE3', 'PWE4', 'PWE5'],
 'charnila_2026_behavioral_intention': ['BI1', 'BI2', 'BI3', 'BI4', 'BI5'],
 'charnila_2026_continuous_usage': ['CU1', 'CU2', 'CU3', 'CU4', 'CU5'],
 'charnila_2026_digital_fin_inclusion': ['DFI1', 'DFI2', 'DFI3', 'DFI4', 'DFI5']}
# (lo, hi) response range per table
RANGES = {'charnila_2026_attitude': (1, 5),
 'charnila_2026_subjective_norm': (1, 5),
 'charnila_2026_behavioral_control': (1, 5),
 'charnila_2026_women_empowerment': (1, 5),
 'charnila_2026_behavioral_intention': (1, 5),
 'charnila_2026_continuous_usage': (1, 5),
 'charnila_2026_digital_fin_inclusion': (1, 5)}
# source columns deliberately not shipped, with the reason
NOT_CARRIED = {}

def load(content):
    d = pd.read_excel(io.BytesIO(content), sheet_name='DATA')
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
