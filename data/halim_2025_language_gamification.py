#!/usr/bin/env python3
# Source: https://zenodo.org/records/14733243
# DOI: 10.5281/zenodo.14733243 (data)
#   Halim E, Al Farras MH (2025). Gamification Implementation in Online Language Learning Platform [Data set]. Zenodo.
# License: CC BY 4.0 (Zenodo record metadata)
# Data: "Responden hafizh.csv": 247 users of an online language-learning platform (Google Forms, 5-point Likert per the
#   record). A different study from halim_2024_* (zenodo 13953035 / 13909805).
# Tables, item = the deposit's code: _usefulness (PU1-3, perceived usefulness), _ease_of_use (PEU1-4, perceived ease of use)
#   and _behavioral_intention (BI1-4), the standard TAM abbreviations; P1-5, CM1-4, AM1-5 and OCD1-4 are not expanded in the
#   record, so those tables keep the codes (_p, _cm, _am, _ocd).
# Covariates: none in the file.
# Screens: no timestamp; 50 rows repeat another's answers, 51 of 247 respondents straightline, accounting for all but
#   two; pinned below.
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
URL = 'https://zenodo.org/api/records/14733243/files/Responden%20hafizh.csv/content'
N_ROWS = 247
EXPECTED_DUP_ROWS = 50
ID_COL = None
WAVE_COL = None
COVS = {}
COV_MAPS = {}
BLOCKS = {'halim_2025_language_p': ['P1', 'P2', 'P3', 'P4', 'P5'],
 'halim_2025_language_cm': ['CM1', 'CM2', 'CM3', 'CM4'],
 'halim_2025_language_am': ['AM1', 'AM2', 'AM3', 'AM4', 'AM5'],
 'halim_2025_language_ocd': ['OCD1', 'OCD2', 'OCD3', 'OCD4'],
 'halim_2025_language_usefulness': ['PU1', 'PU2', 'PU3'],
 'halim_2025_language_ease_of_use': ['PEU1', 'PEU2', 'PEU3', 'PEU4'],
 'halim_2025_language_behavioral_intention': ['BI1', 'BI2', 'BI3', 'BI4']}
# (lo, hi) response range per table
RANGES = {'halim_2025_language_p': (1, 5),
 'halim_2025_language_cm': (1, 5),
 'halim_2025_language_am': (1, 5),
 'halim_2025_language_ocd': (1, 5),
 'halim_2025_language_usefulness': (1, 5),
 'halim_2025_language_ease_of_use': (1, 5),
 'halim_2025_language_behavioral_intention': (1, 5)}
# source columns deliberately not shipped, with the reason
NOT_CARRIED = {}

def load(content):
    d = pd.read_csv(io.BytesIO(content), sep=None, engine="python", encoding="utf-8-sig")
    d.columns = [str(c).strip() for c in d.columns]
    d = d.dropna(how="all").reset_index(drop=True)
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
