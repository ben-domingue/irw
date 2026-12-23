#!/usr/bin/env python3
# Source: https://doi.org/10.3389/fpsyg.2022.836109.s001 (Frontiers Data Sheet 1, figshare 20186360)
# DOI: 10.3389/fpsyg.2022.836109 (paper); 10.3389/fpsyg.2022.836109.s001 (data)
#   Khan NU, Cheng J, Yasir M, Saufi RA, Nawi NC, Bazkiaei HA (2022). Antecedents of Employee Green Behavior in the
#   Hospitality Industry. Frontiers in Psychology, 13, 836109.
# License: CC BY 4.0 (figshare record of the Frontiers supplement, and the article)
# Data: one CSV, 224 hotel employees, 31 items on 1-5, three blocks named in the headers, one table each:
#   EthicalLeadership1-10 (environmental-specific ethical leadership), GreenBehavior1-13 (employee green
#   behaviour), GreenClimate1-8 (psychological green climate). `item` is the source column name.
# Covariates: none in the file.
# Screens: 4 straightliners; 5 repeated answer rows over the 31 items, left in. Item means and inter-item
#   correlations vary (within-block mean r .49-.54; between-block r mean .69).
# PII: none; 0 text columns (31 numeric columns).
# Item text: not shipped -- codes only; the wording is in the article's measures section (adapted published scales).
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
URL = "https://ndownloader.figshare.com/files/36088826"
N_ROWS = 224
EXPECTED_DUP_ROWS = 5
EXPECTED_STRAIGHTLINERS = 4
ID_COL = None
P = "khan_2022_"
BLOCKS = {P + "green_ethical_leadership": [f"EthicalLeadership{i}" for i in range(1, 11)],
          P + "employee_green_behavior": [f"GreenBehavior{i}" for i in range(1, 14)],
          P + "green_climate": [f"GreenClimate{i}" for i in range(1, 9)]}
PERMITTED = {k: [1, 2, 3, 4, 5] for k in BLOCKS}
RECODE = {}
COVS = {}
DERIVED = {}
NOT_CARRIED = {}


def load():
    return pd.read_csv(io.BytesIO(get(URL)))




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
