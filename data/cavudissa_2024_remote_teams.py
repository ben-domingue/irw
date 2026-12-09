#!/usr/bin/env python3
# Source: https://zenodo.org/records/11460234
# DOI: 10.5281/zenodo.11460234 (data)
#   Cavudissa H, Tam C (2024). data remote team performance and wellbeing [Data set]. Zenodo. https://doi.org/10.5281/zenodo.11460234
# License: CC BY 4.0 (Zenodo record)
# Data: data.csv (Latin-1), 421 rows, 26 items 1-7. The record gives no codebook; BRNT, LDSHP and TMPRFM read as
#   burnout, leadership and team performance, TC, TCFLT and DSPS are left as codes.
# Covariates: age, education, gender, marital status, profession, start/end year of remote work (text as deposited).
# Screens: one respondent (row 172: same 26 answers, age, education, gender, profession) appears eight times, at rows
#   172-175, 187-189, 191; the seven repeats are dropped (421 -> 414). Two other pairs share all 26 answers but differ
#   in age, education and gender; kept. No whole-row duplicate over items + covariates remains.
# PII: country of residence and company location dropped (geographic).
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
URL = 'https://zenodo.org/api/records/11460234/files/data.csv/content'
# member of the deposit zip read (None: URL is the file itself)
ZIP_MEMBER = None
N_ROWS = 414
# whole-row duplicates over items + covariate sources, each examined (see header)
EXPECTED_DUP_ROWS = 0
ID_COL = None
COVS = {'AGE': 'cov_age',
 'Education': 'cov_education',
 'Gender': 'cov_gender',
 'Marital': 'cov_marital_status',
 'Profession': 'cov_profession',
 'Begining of Remote work activity': 'cov_remote_start',
 'End of Remote work activity': 'cov_remote_end'}
COV_MAPS = {'cov_gender': {'Male': 'male',
                'Female': 'female',
                'Prefer no to say': 'prefer_not_to_say',
                'Prefiro não dizer': 'prefer_not_to_say'}}
RENAME = {}
BLOCKS = {'cavudissa_2024_tc': ['TC1', 'TC2', 'TC3', 'TC4'],
 'cavudissa_2024_burnout': ['BRNT1', 'BRNT2', 'BRNT3', 'BRNT4', 'BRNT5'],
 'cavudissa_2024_tcflt': ['TCFLT1', 'TCFLT2', 'TCFLT3', 'TCFLT4'],
 'cavudissa_2024_leadership': ['LDSHP1', 'LDSHP2', 'LDSHP3', 'LDSHP4'],
 'cavudissa_2024_team_performance': ['TMPRFM1', 'TMPRFM2', 'TMPRFM3', 'TMPRFM4'],
 'cavudissa_2024_dsps': ['DSPS1', 'DSPS2', 'DSPS3', 'DSPS4', 'DSPS5']}
# (lo, hi) response range per table
RANGES = {'cavudissa_2024_tc': (1, 7),
 'cavudissa_2024_burnout': (1, 7),
 'cavudissa_2024_tcflt': (1, 7),
 'cavudissa_2024_leadership': (1, 7),
 'cavudissa_2024_team_performance': (1, 7),
 'cavudissa_2024_dsps': (1, 7)}
# values set to missing per table (documented sentinel / out-of-range codes)
DROP_VALUES = {}
# source columns deliberately not shipped, with the reason
NOT_CARRIED = {'Country of Residence': 'country (geographic, dropped)',
 'Location of the Company': 'company location (geographic, dropped)',
 'KINQ': 'single item, undocumented',
 'KNOVA': 'single item, undocumented'}
# long panels: prep() returns one row per person x wave in column "wave"; tables listed here keep the wave column,
# the rest use wave == WAVE_BASE rows only
WAVE_TABLES = set()
WAVE_BASE = 1


def load(content):
    return pd.read_csv(io.BytesIO(content), header=0, **{'encoding': 'latin-1', 'sep': ';'})


def slug(v):
    """lower-case snake form of a text covariate value"""
    return v if pd.isna(v) else re.sub(r"[^0-9a-z]+", "_", str(v).strip().lower()).strip("_")


REPEATS = [173, 174, 175, 187, 188, 189, 191]


def prep(d):
    """rows 172-175, 187-189 and 191 (0-based) carry the same 26 answers, age, education, gender and profession: one
    respondent's record submitted eight times. The first (172) is kept, the seven repeats dropped."""
    items = [c for c in d.columns[:26]]
    ref = d.loc[172, items + ["AGE", "Education", "Gender", "Profession"]]
    assert all((d.loc[i, ref.index] == ref).all() for i in REPEATS)
    return d.drop(index=REPEATS).reset_index(drop=True)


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
