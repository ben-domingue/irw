#!/usr/bin/env python3
# Source: https://doi.org/10.6084/m9.figshare.31878211.v1
# DOI: 10.6084/m9.figshare.31878211.v1 (data)
#   Tsai CC (2026). Place Attachment, Entrepreneurial Self-Efficacy, and Innovation and Entrepreneurship Education: Explaining Returnee Entrepreneurial Intention among Vocational-College Students in China [Data set]. figshare. https://doi.org/10.6084/m9.figshare.31878211.v1
# License: CC BY 4.0 (figshare record)
# Data: Original Code.sav, 1,201 students, 1-5. Block names come from the SPSS labels of the deposit's composite
#   columns (Aai 地方依赖 place dependence, Abi 地方认同 place identity, Cai 实践教育 / Cbi 理论教育 / Cci 氛围教育, Dai 机会识别,
#   Dbi 管理效能, Dci 关系效能, Ddi 风险承担); B is read as returnee intention from the composite 返乡i. No item wording.
#   The record lists the file twice; the two copies are the same size and the first is read.
# Covariates: gender, year of study (1-3), hometown type (rural / urban).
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
URL = 'https://ndownloader.figshare.com/files/63212305'
# member of the deposit zip read (None: URL is the file itself)
ZIP_MEMBER = None
N_ROWS = 1201
# whole-row duplicates over items + covariate sources, each examined (see header)
EXPECTED_DUP_ROWS = 0
ID_COL = 'id'
COVS = {'性别': 'cov_gender', '年级': 'cov_grade', '籍贯': 'cov_hometown'}
COV_MAPS = {'cov_gender': {1.0: 'male', 2.0: 'female'}, 'cov_hometown': {1.0: 'rural', 2.0: 'urban'}}
RENAME = {}
BLOCKS = {'tsai_2026_ret_place_dependence': ['Aa1', 'Aa2', 'Aa3', 'Aa4'],
 'tsai_2026_ret_place_identity': ['Ab1', 'Ab2', 'Ab3', 'Ab4'],
 'tsai_2026_ret_returnee_intention': ['B1', 'B2', 'B3', 'B4', 'B5'],
 'tsai_2026_ret_practical_education': ['Ca1', 'Ca2', 'Ca3', 'Ca4', 'Ca5'],
 'tsai_2026_ret_theoretical_education': ['Cb1', 'Cb2', 'Cb3', 'Cb4'],
 'tsai_2026_ret_education_climate': ['Cc1', 'Cc2'],
 'tsai_2026_ret_ese_opportunity': ['Da1', 'Da2', 'Da3', 'Da4'],
 'tsai_2026_ret_ese_management': ['Db1', 'Db2', 'Db3', 'Db4'],
 'tsai_2026_ret_ese_relationship': ['Dc1', 'Dc2', 'Dc3', 'Dc4'],
 'tsai_2026_ret_ese_risk': ['Dd1', 'Dd2', 'Dd3', 'Dd4']}
# (lo, hi) response range per table
RANGES = {'tsai_2026_ret_place_dependence': (1, 5),
 'tsai_2026_ret_place_identity': (1, 5),
 'tsai_2026_ret_returnee_intention': (1, 5),
 'tsai_2026_ret_practical_education': (1, 5),
 'tsai_2026_ret_theoretical_education': (1, 5),
 'tsai_2026_ret_education_climate': (1, 5),
 'tsai_2026_ret_ese_opportunity': (1, 5),
 'tsai_2026_ret_ese_management': (1, 5),
 'tsai_2026_ret_ese_relationship': (1, 5),
 'tsai_2026_ret_ese_risk': (1, 5)}
# values set to missing per table (documented sentinel / out-of-range codes)
DROP_VALUES = {}
# source columns deliberately not shipped, with the reason
NOT_CARRIED = {'Aai': 'composite / derived score, not carried',
 'Abi': 'composite / derived score, not carried',
 '地方i': 'composite / derived score, not carried',
 '返乡i': 'composite / derived score, not carried',
 'Cai': 'composite / derived score, not carried',
 'Cbi': 'composite / derived score, not carried',
 'Cci': 'composite / derived score, not carried',
 '创新i': 'composite / derived score, not carried',
 'Dai': 'composite / derived score, not carried',
 'Dbi': 'composite / derived score, not carried',
 'Dci': 'composite / derived score, not carried',
 'Ddi': 'composite / derived score, not carried',
 '自我i': 'composite / derived score, not carried',
 'xz': 'composite / derived score, not carried',
 'fcjh': 'composite / derived score, not carried'}
# long panels: prep() returns one row per person x wave in column "wave"; tables listed here keep the wave column,
# the rest use wave == WAVE_BASE rows only
WAVE_TABLES = set()
WAVE_BASE = 1


def load(content):
    import pyreadstat, tempfile
    with tempfile.NamedTemporaryFile(suffix=".sav") as f:
        f.write(content); f.flush()
        d, _ = pyreadstat.read_sav(f.name, user_missing=False)
    return d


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
