#!/usr/bin/env python3
# Source: https://figshare.com/articles/dataset/35084242
# DOI: 10.6084/m9.figshare.35084242 (data)
#   Wang Y (2026). Bonding Beyond Distance: Constructing Tea Ritual Interaction and Its Impact on Intra-Tourist Emotional
#   Solidarity and Destination Loyalty [Data set]. figshare.
# License: CC BY 4.0 (figshare record)
# Data: data.sav: 351 tea tourists (online questionnaire, 18-25 Nov 2024, the record's 351 valid responses); every
#   item carries the same seven-point value labels, 1 = 极其不同意 (extremely disagree) .. 4 = 中立 (neutral) .. 7 =
#   非常同意 (strongly agree), as stored.
# Tables, item = the deposit's code: _destination_loyalty (DL1-6, the record's "destination loyalty"); the record names
#   ritual interaction and emotional solidarity as the other two constructs but does not say which of the remaining
#   six code blocks belongs to which, so those keep the codes: _com (COM1-5), _fair (FAIR1-3), _ce (CE1-5), _rs
#   (RS1-3), _sp (SP1-4), _se (SE1-5).
# id: the depositor's 序号 (index).
# Covariates (value labels): cov_gender (1 男 male, 2 女 female), cov_age_group (six bands), cov_education (five
#   levels), cov_first_visit (Q12, first visit to this tea destination: yes/no), cov_completion_time_s (totalseconds,
#   所用时间). totalvalue (总分, the platform's total score) is derived: not carried.
# Screens: no whole-row duplicates; no timestamp beyond completion time.
# PII: none.
# Item text: not shipped -- codes only in the deposit (the .sav carries no variable labels on the items).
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
URL = 'https://ndownloader.figshare.com/files/71743702'
N_ROWS = 351
EXPECTED_DUP_ROWS = 0
ID_COL = 'index'
WAVE_COL = None
COVS = {'Q11': 'cov_education',
 'Q12': 'cov_first_visit',
 'age': 'cov_age_group',
 'gender': 'cov_gender',
 'totalseconds': 'cov_completion_time_s'}
COV_MAPS = {'cov_age_group': {1: 'under_20', 2: '21_30', 3: '31_40', 4: '41_50', 5: '51_60', 6: 'over_61'},
 'cov_education': {1: 'junior_high_or_below',
                   2: 'high_school_or_vocational',
                   3: 'junior_college',
                   4: 'bachelor',
                   5: 'postgraduate'},
 'cov_first_visit': {1: 'yes', 2: 'no'},
 'cov_gender': {1: 'male', 2: 'female'}}
BLOCKS = {'wang_2026_tea_destination_loyalty': ['DL1', 'DL2', 'DL3', 'DL4', 'DL5', 'DL6'],
 'wang_2026_tea_com': ['COM1', 'COM2', 'COM3', 'COM4', 'COM5'],
 'wang_2026_tea_fair': ['FAIR1', 'FAIR2', 'FAIR3'],
 'wang_2026_tea_ce': ['CE1', 'CE2', 'CE3', 'CE4', 'CE5'],
 'wang_2026_tea_rs': ['RS1', 'RS2', 'RS3'],
 'wang_2026_tea_sp': ['SP1', 'SP2', 'SP3', 'SP4'],
 'wang_2026_tea_se': ['SE1', 'SE2', 'SE3', 'SE4', 'SE5']}
# (lo, hi) response range per table
RANGES = {'wang_2026_tea_destination_loyalty': (1, 7),
 'wang_2026_tea_com': (1, 7),
 'wang_2026_tea_fair': (1, 7),
 'wang_2026_tea_ce': (1, 7),
 'wang_2026_tea_rs': (1, 7),
 'wang_2026_tea_sp': (1, 7),
 'wang_2026_tea_se': (1, 7)}
# source columns deliberately not shipped, with the reason
NOT_CARRIED = {'totalvalue': 'platform total score, derived'}

def load(content):
    import pyreadstat, tempfile
    with tempfile.NamedTemporaryFile(suffix=".sav") as f:
        f.write(content); f.flush()
        d, meta = pyreadstat.read_sav(f.name)
    lab = meta.variable_value_labels
    assert all(lab.get(c) == lab.get("DL1") for c in d.columns[3:34]) and lab["DL1"][4.0] == "中立"
    return d


def prep(d):
    d["totalseconds"] = pd.to_numeric(d["totalseconds"], errors="raise")
    d["index"] = pd.to_numeric(d["index"], errors="raise").astype(int)
    for c in ["gender", "age", "Q11", "Q12"]:
        d[c] = d[c].astype(int)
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
