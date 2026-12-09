#!/usr/bin/env python3
# Source: https://data.mendeley.com/datasets/8jyz7pzx25
# DOI: 10.17632/8jyz7pzx25.2 (data)
#   Adewale B (2021). Survey Data on Place Attachment in Core Areas of Nigerian Cities: A case in Oke-Foko, Ibadan [Data set]. Mendeley Data. https://doi.org/10.17632/8jyz7pzx25.2
# License: CC BY 4.0 (Mendeley Data record)
# Data: 'SPSS DATA.sav', 856 respondents; SPSS variable labels carry the English statements and value labels the
#   codes (0 = no response). The xls twin in the record is the same data and is not used.
# Covariates: gender, occupation, age band, education.
# Screens: 16 whole-row duplicates over items + covariates: 11 are uniform or two-valued rows; two varied pairs are adjacent
#   (rows 126/127, 828/829). Kept, pinned.
# PII: none
# Item text: not shipped -- cheap later: the SPSS variable labels hold the English statements.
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
URL = 'https://data.mendeley.com/public-api/zip/8jyz7pzx25/download/2'
# member of the deposit zip read (None: URL is the file itself)
ZIP_MEMBER = 'New folder/SPSS DATA.sav'
N_ROWS = 856
# whole-row duplicates over items + covariate sources, each examined (see header)
EXPECTED_DUP_ROWS = 16
ID_COL = None
COVS = {'a1': 'cov_gender', 'a2': 'cov_occupation', 'a4': 'cov_age_band', 'a7': 'cov_education'}
COV_MAPS = {'cov_gender': {1.0: 'male', 2.0: 'female'},
 'cov_occupation': {1.0: 'public_servant',
                    2.0: 'privately_employed',
                    3.0: 'self_employed',
                    4.0: 'unemployed',
                    5.0: 'retiree',
                    6.0: 'artisan',
                    7.0: 'student',
                    8.0: 'other'},
 'cov_age_band': {1.0: 'lt_20', 2.0: '20_30', 3.0: '31_40', 4.0: '41_50', 5.0: '51_60', 6.0: '61_70', 7.0: 'gt_70'},
 'cov_education': {1.0: 'no_formal',
                   2.0: 'primary',
                   3.0: 'junior_secondary',
                   4.0: 'o_level',
                   5.0: 'ond',
                   6.0: 'hnd_bsc_ba',
                   7.0: 'masters',
                   8.0: 'doctorate',
                   9.0: 'other'}}
RENAME = {}
BLOCKS = {'adewale_2021_okefoko_place_attachment': ['b1',
                                           'b2',
                                           'b3',
                                           'b4',
                                           'b5',
                                           'b6',
                                           'b7',
                                           'b8',
                                           'b9',
                                           'b10',
                                           'b11',
                                           'b12',
                                           'b13',
                                           'b14',
                                           'b15',
                                           'b16',
                                           'b17',
                                           'b18',
                                           'b19',
                                           'b20'],
 'adewale_2021_okefoko_res_satisfaction': ['d1',
                                           'd2',
                                           'd3',
                                           'd4',
                                           'd5',
                                           'd6',
                                           'd7',
                                           'd8',
                                           'd9',
                                           'd10',
                                           'd11',
                                           'd12',
                                           'd13',
                                           'd14',
                                           'd15',
                                           'd16',
                                           'd17',
                                           'd18',
                                           'd19',
                                           'd20',
                                           'd21']}
# (lo, hi) response range per table
RANGES = {'adewale_2021_okefoko_place_attachment': (1, 5), 'adewale_2021_okefoko_res_satisfaction': (1, 5)}
# values set to missing per table (documented sentinel / out-of-range codes)
DROP_VALUES = {}
# source columns deliberately not shipped, with the reason
NOT_CARRIED = {'a3': 'single household / tenure question',
 'a5': 'single household / tenure question',
 'a6': 'single household / tenure question',
 'a8': 'single household / tenure question',
 'a9': 'single household / tenure question',
 'a10': 'single household / tenure question',
 'a11': 'single household / tenure question',
 'a12': 'single household / tenure question',
 'c1': 'single security-adequacy item',
 'c2': 'home-based enterprise present',
 'c3': 'home-based enterprise type'}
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
    """0 = 'no response' on every item and covariate: set missing. b7, b8 and b14 each hold one out-of-range value
    (12 or 24), entry errors on a 0-5 coding: set missing."""
    for c in ['b1', 'b2', 'b3', 'b4', 'b5', 'b6', 'b7', 'b8', 'b9', 'b10', 'b11', 'b12', 'b13', 'b14', 'b15', 'b16', 'b17', 'b18', 'b19', 'b20', 'd1', 'd2', 'd3', 'd4', 'd5', 'd6', 'd7', 'd8', 'd9', 'd10', 'd11', 'd12', 'd13', 'd14', 'd15', 'd16', 'd17', 'd18', 'd19', 'd20', 'd21']:
        d.loc[~d[c].isin([1, 2, 3, 4, 5]), c] = np.nan
    for c in ["a4", "a7"]:
        d.loc[d[c] == 0, c] = np.nan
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
