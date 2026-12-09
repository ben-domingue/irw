#!/usr/bin/env python3
# Source: https://zenodo.org/records/18370332
# DOI: 10.5281/zenodo.18370332 (data)
#   Charbaji S, El Asmar K, McCall SJ, Saad GE, Chaaya M (2026). Caregiver Burden and Mental Health Among Informal Caregivers of Older Adults in Lebanon [Data set]. Zenodo. https://doi.org/10.5281/zenodo.18370332
# License: CC BY 4.0 (Zenodo record)
# Data: Final Data.sav, 739 caregivers. SRQ-20 (0/1) for 731; ZBI-22 (0-4) for the 144 whose older adult needs care.
# Not carried: Age (values include 633, 653, 713, 813 and 1982 among plausible ages; not usable as an age).
# Covariates: gender, married, education, employed, co-resident, relationship, care arrangement, main carer (recoded 0/1/2 as deposited).
# Screens: 327 whole-row duplicates over items + covariates (408 rows involved; Age is not carried, see below): on the
#   20 binary SRQ items 328 of them answer no to all, 80 say yes to one or two; 399 have no ZBI answers and 9 have ZBI
#   sums of 0 or 2; demographics are 0/1/2 recodes. 409 of 731 caregivers answer no to all 20 SRQ items, so these
#   are low-variation patterns, not varied ones; kept, pinned.
# PII: location dropped (geographic).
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
URL = 'https://zenodo.org/api/records/18370332/files/Final%20Data.sav/content'
# member of the deposit zip read (None: URL is the file itself)
ZIP_MEMBER = None
N_ROWS = 731
# whole-row duplicates over items + covariate sources, each examined (see header)
EXPECTED_DUP_ROWS = 327
ID_COL = None
COVS = {'Gender': 'cov_gender',
 'CAREMARrecoded': 'cov_married',
 'Educationcategories_recoded': 'cov_education',
 'CJOBrecoded': 'cov_employed',
 'CARELIVE': 'cov_lives_with_older_adult',
 'RelationshipToOlderAdult': 'cov_relationship',
 'CareArrangementrecoded': 'cov_care_arrangement',
 'CAREWHORECODED': 'cov_main_carer'}
COV_MAPS = {}
RENAME = {}
BLOCKS = {'charbaji_2026_srq20': ['SRQ1',
                         'SRQ2',
                         'SRQ3',
                         'SRQ4',
                         'SRQ5',
                         'SRQ6',
                         'SRQ7',
                         'SRQ8',
                         'SRQ9',
                         'SRQ10',
                         'SRQ11',
                         'SRQ12',
                         'SRQ13',
                         'SRQ14',
                         'SRQ15',
                         'SRQ16',
                         'SRQ17',
                         'SRQ18',
                         'SRQ19',
                         'SRQ20'],
 'charbaji_2026_zbi': ['zbi_1',
                       'zbi_2',
                       'zbi_3',
                       'zbi_4',
                       'zbi_5',
                       'zbi_6',
                       'zbi_7',
                       'zbi_8',
                       'zbi_9',
                       'zbi_10',
                       'zbi_11',
                       'zbi_12',
                       'zbi_13',
                       'zbi_14',
                       'zbi_15',
                       'zbi_16',
                       'zbi_17',
                       'zbi_18',
                       'zbi_19',
                       'zbi_20',
                       'zbi_21',
                       'zbi_22']}
# (lo, hi) response range per table
RANGES = {'charbaji_2026_srq20': (0, 1), 'charbaji_2026_zbi': (0, 4)}
# values set to missing per table (documented sentinel / out-of-range codes)
DROP_VALUES = {}
# source columns deliberately not shipped, with the reason
NOT_CARRIED = {}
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


KEEP = ["Gender", "CAREMARrecoded", "Educationcategories_recoded", "CJOBrecoded", "CARELIVE", "RelationshipToOlderAdult",
        "CareArrangementrecoded", "CAREWHORECODED"]


def prep(d):
    """ZBI columns 'section_Informantsection_i_2_2_3ZB<k>_2' renamed zbi_<k>. Not carried: the care-need single item
    (CARENEED), location (geographic), burden and SRQ cutoff dichotomies, interaction term, filter_$. Rows with no
    answer on either block are dropped (739 -> 731)."""
    z = {c: "zbi_" + re.search(r"ZB(\d+)_2$", c).group(1) for c in d.columns if re.search(r"3ZB\d+_2$", c)}
    assert len(z) == 22
    d = d.rename(columns=z)
    items = list(z.values()) + [f"SRQ{i}" for i in range(1, 21)]
    d = d[d[items].notna().any(axis=1)].copy()
    return d[KEEP + items].reset_index(drop=True)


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
