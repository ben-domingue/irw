#!/usr/bin/env python3
# Source: https://zenodo.org/records/21485073
# DOI: 10.5281/zenodo.21485073 (data)
#   Tran K (2026). Survey data for: Two Roads from Disclosure — an influencer marketing study (N = 701) [Data set]. Zenodo. https://doi.org/10.5281/zenodo.21485073
# License: CC BY 4.0 (Zenodo record)
# Data: smartpls_701valid_v2.csv, 701 valid responses (ID 1-701), 1-7 except SKEP 1-5. The record names the
#   constructs only by code (PC, PDC, IMI, REC, TA, PIA, PSR, PI, plus FIL); tables keep them. SKEP ships raw; the
#   deposit's SKEP*_r columns are exact reversed copies.
# Covariates: survey branch (NHANH A/B/C), age, gender, education, main platform, completion time in seconds.
# Screens: whole-row duplicates over items + covariate sources pinned below; none.
# PII: none
# Item text: not shipped -- codes only in the deposit.
import io
import os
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

OUT = Path(os.environ.get("IRW_OUT_DIR") or REPO_ROOT / "automated_finding" / "irw_output")
OUT.mkdir(parents=True, exist_ok=True)
URL = 'https://zenodo.org/api/records/21485073/files/smartpls_701valid_v2.csv/content'
# member of the deposit zip read (None: URL is the file itself)
ZIP_MEMBER = None
N_ROWS = 701
# whole-row duplicates over items + covariate sources, each examined (see header)
EXPECTED_DUP_ROWS = 0
ID_COL = 'ID'
COVS = {'NHANH': 'cov_branch',
 'TUOI': 'cov_age',
 'GIOI_TINH': 'cov_gender',
 'HOC_VAN': 'cov_education',
 'NEN_TANG': 'cov_platform',
 'THOI_GIAN_LAM_GIAY': 'cov_completion_time_s'}
COV_MAPS = {'cov_branch': {'A': 'a', 'B': 'b', 'C': 'c'},
 'cov_gender': {'Nữ': 'female', 'Nam': 'male', 'khác': 'other', 'không trả lời': 'no_answer'},
 'cov_education': {'Đại học': 'university',
                   'Trung cấp/Cao đẳng': 'vocational_college',
                   'THPT trở xuống': 'upper_secondary_or_less',
                   'Sau đại học': 'postgraduate'},
 'cov_platform': {'TikTok': 'tiktok',
                  'Facebook': 'facebook',
                  'Instagram': 'instagram',
                  'YouTube': 'youtube',
                  'Khác': 'other',
                  'Zalo': 'zalo'}}
RENAME = {}
BLOCKS = {'tran_2026_disclosure_pia': ['PIA1', 'PIA2', 'PIA3'],
 'tran_2026_disclosure_pc': ['PC1', 'PC2', 'PC3', 'PC4'],
 'tran_2026_disclosure_fil': ['FIL1', 'FIL2', 'FIL3'],
 'tran_2026_disclosure_psr': ['PSR1', 'PSR2', 'PSR3', 'PSR4'],
 'tran_2026_disclosure_rec': ['REC1', 'REC2', 'REC3'],
 'tran_2026_disclosure_pdc': ['PDC1', 'PDC2', 'PDC3'],
 'tran_2026_disclosure_imi': ['IMI1', 'IMI2', 'IMI3', 'IMI4'],
 'tran_2026_disclosure_ta': ['TA1', 'TA2', 'TA3', 'TA4', 'TA5', 'TA6', 'TA7'],
 'tran_2026_disclosure_marker': ['MARKER1', 'MARKER2', 'MARKER3'],
 'tran_2026_disclosure_pi': ['PI1', 'PI2', 'PI3'],
 'tran_2026_disclosure_skepticism': ['SKEP1', 'SKEP2', 'SKEP3', 'SKEP4', 'SKEP5', 'SKEP6', 'SKEP7', 'SKEP8', 'SKEP9']}
# (lo, hi) response range per table
RANGES = {'tran_2026_disclosure_pia': (1, 7),
 'tran_2026_disclosure_pc': (1, 7),
 'tran_2026_disclosure_fil': (1, 7),
 'tran_2026_disclosure_psr': (1, 7),
 'tran_2026_disclosure_rec': (1, 7),
 'tran_2026_disclosure_pdc': (1, 7),
 'tran_2026_disclosure_imi': (1, 7),
 'tran_2026_disclosure_ta': (1, 7),
 'tran_2026_disclosure_marker': (1, 7),
 'tran_2026_disclosure_pi': (1, 7),
 'tran_2026_disclosure_skepticism': (1, 5)}
# values set to missing per table (documented sentinel / out-of-range codes)
DROP_VALUES = {}
# source columns deliberately not shipped, with the reason
NOT_CARRIED = {'SKEP1_r': 'reverse-scored copy of SKEP (raw + copy = 6 on every row), not carried',
 'SKEP2_r': 'reverse-scored copy of SKEP (raw + copy = 6 on every row), not carried',
 'SKEP3_r': 'reverse-scored copy of SKEP (raw + copy = 6 on every row), not carried',
 'SKEP4_r': 'reverse-scored copy of SKEP (raw + copy = 6 on every row), not carried',
 'SKEP5_r': 'reverse-scored copy of SKEP (raw + copy = 6 on every row), not carried',
 'SKEP6_r': 'reverse-scored copy of SKEP (raw + copy = 6 on every row), not carried',
 'SKEP7_r': 'reverse-scored copy of SKEP (raw + copy = 6 on every row), not carried',
 'SKEP8_r': 'reverse-scored copy of SKEP (raw + copy = 6 on every row), not carried',
 'SKEP9_r': 'reverse-scored copy of SKEP (raw + copy = 6 on every row), not carried',
 'SKEP_total': 'sum score',
 'AC1': 'attention check (constant: data already screened)',
 'AC2': 'attention check (constant)',
 'THOI_GIAN_FOLLOW': 'how long following the influencer (band), not carried',
 'QUY_MO_FOLLOWER': 'influencer follower band, not carried',
 'DA_MUA': 'has bought (yes/no), not carried',
 'TAN_SUAT_MUA': 'purchase frequency band, not carried',
 'CHI_TIEU_ONLINE': 'online spending band, not carried',
 'GIO_MXH_NGAY': 'daily social-media hours band, not carried'}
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
