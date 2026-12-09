#!/usr/bin/env python3
# Source: https://data.mendeley.com/datasets/83vrthkbcp
# DOI: 10.17632/83vrthkbcp.1 (data)
#   Demissie D (2023). Leadership Style and Academic Achievement of Students [Data set]. Mendeley Data. https://doi.org/10.17632/83vrthkbcp.1
# License: CC BY 4.0 (Mendeley Data record)
# Data: 'dataset 2023 1.sav', 328 respondents, 1-5; SPSS variable labels carry the English item wording with the
#   subscale in brackets, and value labels give the covariate codes. Composites (subscale means, which match the items
#   in every row) are not carried. The qualification variable's label repeats the achievement question but its values are
#   diploma / first / second degree.
# Covariates: respondent type (teacher / school leader), gender, age band, qualification, field, school achievement level,
#   school inspection level.
# Screens: whole-row duplicates over items + covariate sources pinned below; none.
# PII: none
# Item text: not shipped -- cheap later: the SPSS variable labels hold the item wording.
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
URL = 'https://data.mendeley.com/public-api/zip/83vrthkbcp/download/1'
# member of the deposit zip read (None: URL is the file itself)
ZIP_MEMBER = 'Leadership Style and Academic Achievement of Students/dataset 2023 1.sav'
N_ROWS = 328
# whole-row duplicates over items + covariate sources, each examined (see header)
EXPECTED_DUP_ROWS = 0
ID_COL = None
COVS = {'respondent': 'cov_respondent_type',
 'sex': 'cov_gender',
 'age': 'cov_age_band',
 'qualification': 'cov_qualification',
 'field': 'cov_field',
 'achievement': 'cov_school_achievement',
 'level': 'cov_school_level'}
COV_MAPS = {'cov_respondent_type': {1.0: 'teacher', 2.0: 'school_leader'},
 'cov_gender': {1.0: 'male', 2.0: 'female'},
 'cov_age_band': {1.0: '22_26', 2.0: '27_31', 3.0: '32_36', 4.0: '37_41', 5.0: 'gt_41'},
 'cov_qualification': {1.0: 'diploma', 2.0: 'first_degree', 3.0: 'second_degree'},
 'cov_field': {1.0: 'natural_science', 2.0: 'social_science', 3.0: 'edlm_supervision', 4.0: 'other'},
 'cov_school_achievement': {1.0: 'very_low', 2.0: 'low', 3.0: 'medium', 4.0: 'high', 5.0: 'very_high'},
 'cov_school_level': {1.0: 'level_ii', 2.0: 'level_iii'}}
RENAME = {}
BLOCKS = {'demissie_2023_transformational': ['IIa',
                                    'IIb',
                                    'IIc',
                                    'IId',
                                    'IIe',
                                    'IIf',
                                    'IMa',
                                    'IMb',
                                    'IMc',
                                    'ISa',
                                    'ISb',
                                    'ISc',
                                    'ICa',
                                    'ICb',
                                    'ICc'],
 'demissie_2023_transactional': ['CRa', 'CRb', 'CRc', 'MBEA1', 'MBEA2', 'MBEA3', 'MBEA4', 'MBEP1', 'MBEP2', 'MBEP3'],
 'demissie_2023_laissez_faire': ['LF1', 'LF2', 'LF3']}
# (lo, hi) response range per table
RANGES = {'demissie_2023_transformational': (1, 5),
 'demissie_2023_transactional': (1, 5),
 'demissie_2023_laissez_faire': (1, 5)}
# values set to missing per table (documented sentinel / out-of-range codes)
DROP_VALUES = {}
# source columns deliberately not shipped, with the reason
NOT_CARRIED = {'II': 'composite score / outlier statistic',
 'IM': 'composite score / outlier statistic',
 'IS': 'composite score / outlier statistic',
 'IC': 'composite score / outlier statistic',
 'MBEA': 'composite score / outlier statistic',
 'MBEP': 'composite score / outlier statistic',
 'CR': 'composite score / outlier statistic',
 'LF': 'composite score / outlier statistic',
 'Transformational': 'composite score / outlier statistic',
 'Transactional': 'composite score / outlier statistic',
 'Laissezfaire': 'composite score / outlier statistic',
 'MAH_1': 'composite score / outlier statistic',
 'COO_1': 'composite score / outlier statistic'}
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
