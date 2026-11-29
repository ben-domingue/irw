#!/usr/bin/env python3
# Source: https://data.mendeley.com/datasets/s2cp7fmgb8
# DOI: 10.17632/s2cp7fmgb8 (data)
#   Eliyana A (2024). [Dataset] Fostering Voice Behavior in Correctional Institutions: Investigating the Role of
#   Organizational Support and Proactive Personality [Data set]. Mendeley Data.
# License: CC BY 4.0 (Mendeley Data record)
# Data: the record's one workbook, sheet Dataset: a row of construct headers, a row of item codes, then 287
#   correctional health service officers in Indonesian correctional institutions (the record's N). No codebook or
#   anchors; every response is within 1-5, so 1-5.
# Tables, item = the deposit's code, constructs as the record names them: _proactive_personality (PP1-10),
#   _work_engagement (VI1-6, DE1-5, AB1-6: vigor, dedication, absorption -- 17 items, one table under
#   the deposit's single "Work Engagement (WE)" header), _voice_behavior (EVB1-6), _org_support (POS1-8, perceived
#   organizational support).
# id: a row index.
# Covariates: none in the file.
# Screens: no id or timestamp. 10 rows repeat another row exactly; 9 are straightliners and the other groups are all
#   5s with the same five POS answers (reverse-worded items answered consistently), scattered (rows 24/205,
#   35/37/75/210), so kept as respondents. Pinned below.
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
URL = 'https://data.mendeley.com/public-files/datasets/s2cp7fmgb8/files/9d630fc6-d887-44c8-ab0d-2f9fc98f8525/file_downloaded'
N_ROWS = 287
EXPECTED_DUP_ROWS = 10
ID_COL = None
WAVE_COL = None
COVS = {}
COV_MAPS = {}
BLOCKS = {'eliyana_2024_proactive_personality': ['PP1',
                                        'PP2',
                                        'PP3',
                                        'PP4',
                                        'PP5',
                                        'PP6',
                                        'PP7',
                                        'PP8',
                                        'PP9',
                                        'PP10'],
 'eliyana_2024_work_engagement': ['VI1',
                                  'VI2',
                                  'VI3',
                                  'VI4',
                                  'VI5',
                                  'VI6',
                                  'DE1',
                                  'DE2',
                                  'DE3',
                                  'DE4',
                                  'DE5',
                                  'AB1',
                                  'AB2',
                                  'AB3',
                                  'AB4',
                                  'AB5',
                                  'AB6'],
 'eliyana_2024_voice_behavior': ['EVB1', 'EVB2', 'EVB3', 'EVB4', 'EVB5', 'EVB6'],
 'eliyana_2024_org_support': ['POS1', 'POS2', 'POS3', 'POS4', 'POS5', 'POS6', 'POS7', 'POS8']}
# (lo, hi) response range per table
RANGES = {'eliyana_2024_proactive_personality': (1, 5),
 'eliyana_2024_work_engagement': (1, 5),
 'eliyana_2024_voice_behavior': (1, 5),
 'eliyana_2024_org_support': (1, 5)}
# source columns deliberately not shipped, with the reason
NOT_CARRIED = {}

def load(content):
    raw = pd.read_excel(io.BytesIO(content), header=None)
    assert str(raw.iat[0, 0]).startswith("Proactive Personality")
    d = raw.iloc[2:].reset_index(drop=True)
    d.columns = [str(c).strip() for c in raw.iloc[1]]
    return d.dropna(how="all")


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
