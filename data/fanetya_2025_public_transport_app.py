#!/usr/bin/env python3
# Source: https://zenodo.org/records/15490553
# DOI: 10.5281/zenodo.15490553 (data)
#   Fanetya S, Yuniastri A, Pardede S, Cassandra C (2025). Questionnaire Dataset for The Study on Determinants of
#   Continuous Use Intention for Public Transport Mobile Apps Among Jakarta Passengers [Data set]. Zenodo.
#   (No article located, 2026-12-22.)
# License: CC BY 4.0 (Zenodo record)
# Data: the raw Google Forms export (semicolon-delimited CSV), 398 rows. 20 respondents who do not use public
#   transport or have never used the JakLingko app were routed past the items and are dropped, leaving the 378
#   rows of the deposit's processed workbook. 40 items on a six-point agreement scale (1-6), eight UTAUT2 blocks
#   of five, one table each: PE performance expectancy, SI social influence, EE effort expectancy, FC facilitating
#   conditions, HM hedonic motivation, PV price value, HB habit, CI continuance intention. `item` is the code that
#   opens each header ("PE1. Aplikasi JakLingko ..." -> PE1).
# Covariates: gender, age group, education. Not carried: residence (city), occupation, income, travel and app use
#   questions (several are multi-response lists).
# Screens: 7 straightliners; 6 repeated answer rows over the 40 items, left in.
# PII: none; the text columns are closed-choice answers (13 text columns examined).
# Item text: not shipped -- the headers are the Indonesian stems, but the blocks are UTAUT2 (Venkatesh, Thong & Xu
#   2012) reworded for the JakLingko app, the domain-swapped technology-acceptance case the register holds.
import io
import json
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
UA = {"User-Agent": "irw-pipeline/1.0"}
URL = ("https://zenodo.org/api/records/15490553/files/Raw%20Data%20of%20Determinants%20of%20Continuous%20Use%20"
       "Intention%20for%20Public%20Transport%20Mobile%20Apps%20Among%20Jakarta%20Passengers.csv/content")
N_ROWS = 378
EXPECTED_DUP_ROWS = 6
EXPECTED_STRAIGHTLINERS = 7
ID_COL = None
P = "fanetya_2025_pt_app_"
PARTS = [("PE", "performance"), ("SI", "social_influence"), ("EE", "effort"), ("FC", "facilitating"),
         ("HM", "hedonic"), ("PV", "price_value"), ("HB", "habit"), ("CI", "continuance")]
BLOCKS = {P + name: [f"{p}{i}" for i in range(1, 6)] for p, name in PARTS}
PERMITTED = {k: [1, 2, 3, 4, 5, 6] for k in BLOCKS}
RECODE = {}
COVS = {"D3. Jenis Kelamin": ("cov_gender", {"Wanita": "female", "Pria": "male"}),
        "D4. Usia\n": ("cov_age_group", {"1. < 18 tahun": "under_18", "2. 18 - 25 tahun": "18-25",
                                         "3. 26 - 30 tahun": "26-30", "4. > 30 tahun": "over_30"}),
        "D6. Tingkat pendidikan terakhir": ("cov_education", {"SMA / Sederajat": "senior_high_school",
                                                              "D1 - D3": "diploma", "S1": "bachelor",
                                                              "S2": "master"})}
DERIVED = {}
NOT_CARRIED = {}


def load():
    d = pd.read_csv(io.BytesIO(get(URL)), sep=";", encoding="utf-8-sig", engine="python")
    ren = {c: m.group(1) for c in d.columns if (m := re.match(r"((?:PE|SI|EE|FC|HM|PV|HB|CI)\d)\. ", c))}
    assert len(ren) == 40, len(ren)
    d = d.rename(columns=ren)
    for c in d.columns:
        if c not in ren.values() and c not in COVS:
            NOT_CARRIED[c] = "screening, residence, occupation, income or travel/app-use question"
    routed = d[list(ren.values())].isna().all(axis=1)
    print("dropped, routed past the items:", int(routed.sum()))
    return d[~routed].reset_index(drop=True)




WAVE_COL = None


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
        assert not d[ID_COL].isna().any(), "missing ids"
        assert not d.duplicated([ID_COL] + ([WAVE_COL] if WAVE_COL else [])).any(), "duplicate ids"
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
    if WAVE_COL:
        d["wave"] = d[WAVE_COL].astype(int)
        covs = ["wave"] + covs
    used = set(items_all) | set(COVS) | set(NOT_CARRIED) | {ID_COL, WAVE_COL, "id", "wave"} | set(covs) | set(DERIVED)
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
