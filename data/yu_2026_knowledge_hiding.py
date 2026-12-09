#!/usr/bin/env python3
# Source: https://data.mendeley.com/datasets/rwc4hc5zw7
# DOI: 10.17632/rwc4hc5zw7.1 (data)
#   Yu SC (2026). Knowledge Hiding [Data set]. Mendeley Data. https://doi.org/10.17632/rwc4hc5zw7.1
# License: CC BY 4.0 (Mendeley Data record)
# Data: data for Mendeley Data-1150612.csv, 302 respondents, 1-5. Block names from the record description
#   (E evasive hiding, P playing dumb, R rationalized hiding, C cohort discrepancy, T TMX, I "SS" -- the record gives only
#   the code SS for I1-I6; the table keeps self_serving as a code-name, not a claim).
# Covariates: gender, age band, education, work years, job title, position type, industry, company age, company size (deposited codes, Chinese headers).
# Screens: whole-row duplicates over items + covariate sources pinned below; none.
# PII: company region column dropped (geographic).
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
URL = 'https://data.mendeley.com/public-api/zip/rwc4hc5zw7/download/1'
# member of the deposit zip read (None: URL is the file itself)
ZIP_MEMBER = 'Knowledge Hiding/data for Mendeley Data-1150612.csv'
N_ROWS = 302
# whole-row duplicates over items + covariate sources, each examined (see header)
EXPECTED_DUP_ROWS = 0
ID_COL = None
COVS = {'性别': 'cov_gender',
 '年龄': 'cov_age_band',
 '您已完成的最高学历': 'cov_education',
 '您参加工作的年限是': 'cov_work_years',
 '您的职称是': 'cov_job_title',
 '您在公司内部的岗位属于': 'cov_position_type',
 '您所从事的行业产业是': 'cov_industry',
 '您所在公司的年龄': 'cov_company_age',
 '您所在公司的规模': 'cov_company_size'}
COV_MAPS = {}
RENAME = {}
BLOCKS = {'yu_2026_ss': ['I1', 'I2', 'I3', 'I4', 'I5', 'I6'],
 'yu_2026_rationalized_hiding': ['R1', 'R2', 'R3', 'R4'],
 'yu_2026_playing_dumb': ['P1', 'P2', 'P3', 'P4'],
 'yu_2026_evasive_hiding': ['EH1', 'EH2', 'EH3', 'EH4'],
 'yu_2026_cohort_discrepancy': ['C1', 'C2', 'C3', 'C4', 'C5', 'C6', 'C7', 'C8'],
 'yu_2026_tmx': ['T1', 'T2', 'T3']}
# (lo, hi) response range per table
RANGES = {'yu_2026_ss': (1, 5),
 'yu_2026_rationalized_hiding': (1, 5),
 'yu_2026_playing_dumb': (1, 5),
 'yu_2026_evasive_hiding': (1, 5),
 'yu_2026_cohort_discrepancy': (1, 5),
 'yu_2026_tmx': (1, 5)}
# values set to missing per table (documented sentinel / out-of-range codes)
DROP_VALUES = {}
# source columns deliberately not shipped, with the reason
NOT_CARRIED = {'您的公司所在地区': 'company region (geographic, dropped)', '您所在公司具有良好的创新氛围和创新激励制度': 'single item (innovation climate)'}
# long panels: prep() returns one row per person x wave in column "wave"; tables listed here keep the wave column,
# the rest use wave == WAVE_BASE rows only
WAVE_TABLES = set()
WAVE_BASE = 1


def load(content):
    return pd.read_csv(io.BytesIO(content), header=0, **{})


def slug(v):
    """lower-case snake form of a text covariate value"""
    return v if pd.isna(v) else re.sub(r"[^0-9a-z]+", "_", str(v).strip().lower()).strip("_")


def prep(d):
    d = d.rename(columns=lambda c: str(c).replace("\ufeff", "").strip())
    return d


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
