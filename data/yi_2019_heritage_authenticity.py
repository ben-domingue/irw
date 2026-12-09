#!/usr/bin/env python3
# Source: https://data.mendeley.com/datasets/fhjv5y3vyp
# DOI: 10.17632/fhjv5y3vyp.1 (data)
#   Yi X (2019). Dataset on perceived authenticity and place attachment  [Data set]. Mendeley Data. https://doi.org/10.17632/fhjv5y3vyp.1
# License: CC BY 4.0 (Mendeley Data record)
# Data: the two 'english version' CSVs in the record (Yongding 2017-7, Kaiping 2019-4), 7-point items named by their
#   English keywords; block assignment follows the record's constructs (object authenticity, place dependence / identity,
#   loyalty).
# Covariates: site (yongding_tulou / kaiping_diaolou).
# Screens: 1 whole-row duplicate over the 15 items + site; kept, pinned.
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
URL = 'https://data.mendeley.com/public-api/zip/fhjv5y3vyp/download/1'
# member of the deposit zip read (None: URL is the file itself)
ZIP_MEMBER = 'Dataset on perceived authenticity and place attachment/2017-7 Fujian Yongding earth building- english version.csv'
N_ROWS = 761
# whole-row duplicates over items + covariate sources, each examined (see header)
EXPECTED_DUP_ROWS = 1
ID_COL = None
COVS = {'site': 'cov_site'}
COV_MAPS = {}
RENAME = {}
BLOCKS = {'yi_2019_heritage_authenticity': ['buildings',
                                   'inner_design',
                                   'auth_surroundings',
                                   'costumes',
                                   'appliances',
                                   'paintings',
                                   'stories'],
 'yi_2019_heritage_place_attachment': ['the_best',
                                       'no_better_than',
                                       'enjoy',
                                       'a_part_of_me',
                                       'identify',
                                       'say_a_lot'],
 'yi_2019_heritage_loyalty': ['revisit', 'recommend', 'visit_others']}
# (lo, hi) response range per table
RANGES = {'yi_2019_heritage_authenticity': (1, 7),
 'yi_2019_heritage_place_attachment': (1, 7),
 'yi_2019_heritage_loyalty': (1, 7)}
# values set to missing per table (documented sentinel / out-of-range codes)
DROP_VALUES = {}
# source columns deliberately not shipped, with the reason
NOT_CARRIED = {}
# long panels: prep() returns one row per person x wave in column "wave"; tables listed here keep the wave column,
# the rest use wave == WAVE_BASE rows only
WAVE_TABLES = set()
WAVE_BASE = 1


def load(content):
    return pd.read_csv(io.BytesIO(content), header=0, **{})


def slug(v):
    """lower-case snake form of a text covariate value"""
    return v if pd.isna(v) else re.sub(r"[^0-9a-z]+", "_", str(v).strip().lower()).strip("_")


KAIPING = 'Dataset on perceived authenticity and place attachment/2019-4 Guangdong Kaiping watchtowers--english version.csv'


def prep(d):
    """The record holds the same instrument at two World Heritage sites; the Yongding file (read above) and the Kaiping
    file (read here from the same zip) are stacked with cov_site. Each file has a running number in its first column
    (restarting within the Yongding file; not a key) and empty trailing columns. The 'environment' item is renamed auth_surroundings. Authenticity asks about six site
    objects: five are common, the sixth is paintings (Yongding) or stories (Kaiping); each is missing at the other site.
    Demographic columns are codes with no labels in the deposit and are not carried."""
    r = requests.get(URL, timeout=300, headers={"User-Agent": "irw-pipeline/1.0"})
    r.raise_for_status()
    k = pd.read_csv(io.BytesIO(zipfile.ZipFile(io.BytesIO(r.content)).read(KAIPING)))
    k.columns = [str(c).strip() for c in k.columns]
    d = d.assign(site="yongding_tulou")
    k = k.assign(site="kaiping_diaolou")
    keep = ['buildings', 'inner design', 'environment', 'costumes', 'appliances', 'paintings', 'stories', 'the best', 'no better than', 'enjoy', 'a part of me', 'identify', 'say a lot', 'revisit', 'recommend', 'visit others'] + ["site"]
    out = pd.concat([d.reindex(columns=keep), k.reindex(columns=keep)], ignore_index=True)
    return out.rename(columns=lambda c: c.replace(" ", "_")).rename(columns={"environment": "auth_surroundings"})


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
