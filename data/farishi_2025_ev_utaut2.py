#!/usr/bin/env python3
# Source: https://zenodo.org/records/17048179
# DOI: 10.5281/zenodo.17048179 (data)
#   Al Farishi, T. M. A., Devren, & Saputra, D. (2025). Factors Driving Electric Vehicle Adoption Intention in
#   Indonesia: An Extended UTAUT2 Approach [Data set]. Zenodo.
# License: CC BY 4.0 (Zenodo record)
# Data: "raw data.xlsx", 259 Indonesian respondents, Feb-Mar 2025, items on 1-5. Shipped: the five three-item UTAUT2
#   constructs, one table each: performance expectancy (PE), social influence (SI), effort expectancy (EE), hedonic
#   motivation (HM), price value (PV). Left out: GI and FC (two items each), PR and EV (three items each, extension
#   constructs not defined in the deposit).
# Covariates: age, gender, domicile city, monthly expenditure band.
# Screens: 1 straightliner over the shipped items; 0 repeated answer rows.
# PII: none (domicile is a city name).
# Item text: not shipped -- the deposit holds codes only.
import io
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
URL = "https://zenodo.org/api/records/17048179/files/raw%20data.xlsx/content"
N_ROWS = 259
EXPECTED_DUP_ROWS = 0
EXPECTED_STRAIGHTLINERS = 1
ID_COL = None
P = "farishi_2025_ev_"
PARTS = [("PE", "performance_expectancy"), ("SI", "social_influence"), ("EE", "effort_expectancy"),
         ("HM", "hedonic_motivation"), ("PV", "price_value")]
BLOCKS = {P + name: [f"{p}{i}" for i in range(1, 4)] for p, name in PARTS}
PERMITTED = {k: [1, 2, 3, 4, 5] for k in BLOCKS}
RECODE = {}
EXP = {"< Rp 1.000.000": "under_1m", "Rp 1.000.001 - Rp 1.500.000": "1m-1.5m", "Rp 1.500.001 - Rp 2.000.000": "1.5m-2m",
       "Rp 2.000.001 - Rp 3.000.000": "2m-3m", "Rp 3.000.001 - Rp 5.000.000": "3m-5m",
       "Rp 5.000.001 - Rp 7.500.000": "5m-7.5m", "> Rp 7.500.000": "over_7.5m"}
COVS = {"Age": ("cov_age", None), "Gender": ("cov_gender", {"Male": "male", "Female": "female"}),
        "Domicile": ("cov_city", None), "Monthly Expenditure": ("cov_monthly_expenditure_idr", EXP)}
DERIVED = {}
NOT_CARRIED = {**{c: "two-item block" for c in ["GI1", "GI2", "FC1", "FC2"]},
               **{f"{p}{i}": "extension construct not defined in the deposit" for p in ["PR", "EV"] for i in (1, 2, 3)}}


def load():
    return pd.read_excel(io.BytesIO(get(URL)))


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
