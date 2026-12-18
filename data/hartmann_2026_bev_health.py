#!/usr/bin/env python3
# Source: https://zenodo.org/records/22035301
# DOI: 10.5281/zenodo.22035301 (data)
#   Hartmann, P. (2026). Survey data on air pollution health concern, health orientation and battery electric vehicle
#   adoption intention [Data set]. Zenodo. (TRANSCLIMA project, University of the Basque Country.)
# License: CC BY 4.0 (Zenodo record)
# Data: "26 BEV health claims.sav", 800 US adults, items on 1-5 with SPSS variable and value labels. Five blocks, one
#   table each, named from the labels: climate change concern (P4_1-4), air pollution health concern (P6_5, P7_1-3),
#   BEV adoption intention (P9_1-3), perceived BEV barriers (P13_1-6), health orientation (P16_1, P16_3-7).
# Covariates: age, gender (P2), US census region, education (P21), household income category (P22), owns an EV.
# Screens: 11 straightliners; 16 repeated answer rows: 8 uniform, 8 in six groups of block-wise endpoint answers
#   (e.g. all 1 on concern, all 5 on barriers) from respondents of different age, gender and region.
# PII: none (the panel respondent code ID is replaced by the row number).
# Item text: not shipped -- the English statements are the SPSS variable labels; cheap later.
import sys
from pathlib import Path

import pandas as pd
import requests

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))
from irw_validate._checks import run_qc  # noqa: E402

OUT = REPO_ROOT / "automated_finding" / "irw_output"
OUT.mkdir(parents=True, exist_ok=True)
UA = {"User-Agent": "irw-pipeline/1.0"}
URL = "https://zenodo.org/api/records/22035301/files/26%20BEV%20health%20claims.sav/content"
N_ROWS = 800
EXPECTED_DUP_ROWS = 16
EXPECTED_STRAIGHTLINERS = 11
ID_COL = None
P = "hartmann_2026_bev_"
BLOCKS = {P + "climate_concern": ["P4_1", "P4_2", "P4_3", "P4_4"],
          P + "air_pollution_concern": ["P6_5", "P7_1", "P7_2", "P7_3"],
          P + "intention": ["P9_1", "P9_2", "P9_3"],
          P + "barriers": [f"P13_{i}" for i in range(1, 7)],
          P + "health_orientation": ["P16_1", "P16_3", "P16_4", "P16_5", "P16_6", "P16_7"]}
PERMITTED = {k: [1, 2, 3, 4, 5] for k in BLOCKS}
RECODE = {}
COVS = {"Age": ("cov_age", None), "P2": ("cov_gender", {1: "male", 2: "female", 3: "other"}),
        "P3": ("cov_region", {1: "northeast", 2: "midwest", 3: "south", 4: "west"}),
        "P21": ("cov_education_code", None), "P22": ("cov_income_code", None),
        "P8_5": ("cov_owns_ev", {0: "no", 1: "yes"})}
DERIVED = {"ID": "panel respondent code, replaced by the row number", "Gender": "female dummy, duplicate of P2",
           "P1R": "age category, recode of Age",
           "Income": "income in dollars, recode of P22"}
NOT_CARRIED = {}


def read_sav(url):
    import tempfile
    import pyreadstat
    with tempfile.NamedTemporaryFile(suffix=".sav") as f:
        f.write(get(url))
        f.flush()
        d, _ = pyreadstat.read_sav(f.name)
    return d


def load():
    return read_sav(URL)


def get(url):
    r = requests.get(url, timeout=300, headers=UA)
    r.raise_for_status()
    return r.content


def main():
    d = load()
    assert len(d) == N_ROWS, len(d)
    items_all = [c for v in BLOCKS.values() for c in v]
    assert len(items_all) == len(set(items_all)), "item in two tables"
    num = d[items_all].apply(pd.to_numeric, errors="raise")
    # whole-row duplicates over the item columns; every one was examined (see header)
    dups = int(num.duplicated().sum())
    assert dups == EXPECTED_DUP_ROWS, ("repeated answer rows", dups)
    straight = int((num.nunique(axis=1) == 1).sum())
    assert straight == EXPECTED_STRAIGHTLINERS, ("straightliners", straight)
    if ID_COL:
        assert not d[ID_COL].isna().any() and not d[ID_COL].duplicated().any(), "duplicate ids"
        d["id"] = d[ID_COL].astype(int)
    else:
        d["id"] = range(1, len(d) + 1)
    covs = []
    for src, (cov, mapping) in COVS.items():
        if mapping is None:
            d[cov] = d[src]
        else:
            d[cov] = d[src].map(mapping)
            assert d[cov].notna().sum() == d[src].notna().sum(), ("unmapped covariate value", cov,
                                                                   sorted(d.loc[d[cov].isna(), src].dropna().unique()))
        covs.append(cov)
    used = set(items_all) | set(COVS) | set(NOT_CARRIED) | {ID_COL, "id"} | set(covs) | set(DERIVED)
    unbalanced = [c for c in d.columns if c not in used]
    assert not unbalanced, ("source columns neither shipped nor explained", unbalanced)
    for c, why in NOT_CARRIED.items():
        print(f"not carried: {c!r} -- {why}")
    shipped = set()
    total = 0
    for name, items in BLOCKS.items():
        assert len(name) <= 40 and name not in shipped, name
        assert len(items) >= 3, (name, "fewer than three items")
        perm = PERMITTED[name]
        t = d[["id"] + covs + items].melt(id_vars=["id"] + covs, var_name="item", value_name="resp")
        t["resp"] = pd.to_numeric(t["resp"], errors="raise")
        t = t.dropna(subset=["resp"])
        if name in RECODE:
            t["resp"] = t["resp"].map(RECODE[name])
            assert t["resp"].notna().all(), (name, "unmapped response")
        assert t["resp"].isin(perm).all(), (name, sorted(t.resp.unique()))
        t["resp"] = t["resp"].astype(int)
        t = t[["id", "item", "resp"] + covs].sort_values(["id", "item"])
        fails = [c for c in run_qc(t, permitted_values=perm) if c.status == "fail"]
        assert not fails, (name, fails)
        shipped.add(name)
        t.to_csv(OUT / f"{name}.csv", index=False)
        total += len(t)
        print(name, len(t), t.id.nunique(), t.item.nunique())
    print("total responses", total)


if __name__ == "__main__":
    main()
