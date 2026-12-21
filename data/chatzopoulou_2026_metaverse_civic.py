#!/usr/bin/env python3
# Source: https://zenodo.org/records/22763861
# DOI: 10.5281/zenodo.22763861 (data)
#   Chatzopoulou I, Tsoutsa P, Fitsilis P (2026). Survey Dataset on the Determinants of Metaverse-Enabled Civic
#   Participation in Smart Cities: An Extended TAM3 Approach [Data set]. Zenodo. (No article located, 2026-12-14.)
# License: CC BY 4.0 (Zenodo record and the deposit's LICENSE.txt)
# Data: data_anonymized.json (the .csv twin is semicolon-delimited with embedded line breaks, so the JSON is read);
#   603 respondents, Greece and abroad: 94 in the pilot (13-14 Nov 2025) and 509 in the main phase (15 Nov 2025 - 29 Apr
#   2026). Fifteen extended-TAM3 constructs on a 1-5 agreement scale (3-4 items each, one table per construct, codes as
#   in the deposit), plus importance ratings (1-5, Not important - Very important) of 19 metaverse civic practices in four
#   groups (PRA_A-D) and of 10 barriers in five groups (BARR_A-E), each shipped as one table. Scale labels and stems from
#   codebook.xlsx.
# Covariates: age group, gender, number of device types, device-use frequency, prior VR/AR experience, residence (blank
#   for the pilot rows), and cov_phase (pilot/main, from the reply date and the README's phase dates; the pilot count of
#   94 matches the README). Dropped: Date (beyond the phase); the two multi-response lists (DEVICES_ACCESS,
#   PRIOR_VRAR_EXP), which the numeric columns summarise; USE, a single frequency question.
# Screens: 9 straightliners; 8 repeated answer rows, all uniform or near-uniform strings (rows that give one value
#   throughout, and one pair, IDs 268/289, answering 5 everywhere but 1 on all four MANX items) -- careless responding, kept.
# PII: none (README describes the anonymisation).
# Item text: shipped (codebook.xlsx variable labels: section instruction + stem; value labels give the options).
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
URL = "https://zenodo.org/api/records/22763861/files/data_anonymized.json/content"
N_ROWS = 603
EXPECTED_DUP_ROWS = 8
EXPECTED_STRAIGHTLINERS = 9
ID_COL = "ID"
P = "chatzopoulou_2026_"
CONSTRUCTS = {"PU": "usefulness", "PEOU": "ease_of_use", "MSE": "self_efficacy", "PEC": "external_control",
              "MPLAY": "playfulness", "MANX": "anxiety", "ENJ": "enjoyment", "SN": "subjective_norm",
              "VOL": "voluntariness", "IMG": "image", "CIR": "civic_relevance", "OUT": "output_quality",
              "RES": "demonstrability", "EXP": "experience", "BI": "intention"}
N_ITEMS = {"PU": 4, "PEOU": 4, "MSE": 4, "PEC": 4, "MPLAY": 4, "MANX": 4, "ENJ": 3, "SN": 4, "VOL": 3, "IMG": 3,
           "CIR": 3, "OUT": 3, "RES": 4, "EXP": 4, "BI": 3}
BLOCKS = {P + "mv_" + v: [f"{k}{i}" for i in range(1, N_ITEMS[k] + 1)] for k, v in CONSTRUCTS.items()}
BLOCKS[P + "mv_practices"] = ([f"PRA_A{i}" for i in range(1, 6)] + [f"PRA_B{i}" for i in range(1, 7)]
                               + [f"PRA_C{i}" for i in range(1, 7)] + ["PRA_D1", "PRA_D2"])
BLOCKS[P + "mv_barriers"] = ["BARR_A1", "BARR_A2", "BARR_B1", "BARR_B2", "BARR_C1", "BARR_C2", "BARR_C3", "BARR_D1",
                             "BARR_E1", "BARR_E2"]
PERMITTED = {k: [1, 2, 3, 4, 5] for k in BLOCKS}
RECODE = {}
COVS = {"AGE_GROUP": ("cov_age_group", {1: "16-34", 2: "35-54", 3: "55_plus"}),
        "GENDER": ("cov_gender", {1: "female", 2: "male", 3: "other", 4: "prefer_not_to_say"}),
        "DEVICES_ACCESS_NUM": ("cov_device_types", None),
        "DEVICE_FREQ": ("cov_device_use_freq", {1: "rarely_or_never", 2: "monthly", 3: "weekly", 4: "daily"}),
        "R5_PriorVRAR": ("cov_prior_vrar", {1: "yes", 2: "no"}),
        "POPR": ("cov_residence", {1: "greece", 2: "other_europe", 3: "america", 4: "other"}),
        "phase": ("cov_phase", None)}
DERIVED = {}
NOT_CARRIED = {"Date": "reply date; only the pilot/main phase is carried",
               "DEVICES_ACCESS": "multi-response list, summarised by DEVICES_ACCESS_NUM",
               "PRIOR_VRAR_EXP": "multi-response list, summarised by R5_PriorVRAR",
               "USE": "single frequency question"}


def load():
    d = pd.DataFrame(json.loads(get(URL)))
    d["phase"] = d["Date"].map(lambda x: "pilot" if x <= "2025-11-14" else "main")
    assert (d["phase"] == "pilot").sum() == 94
    return d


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
