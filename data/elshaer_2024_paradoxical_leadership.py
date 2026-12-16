#!/usr/bin/env python3
# Source: https://zenodo.org/records/11400950
# DOI: 10.5281/zenodo.11400950 (data)
#   Elshaer, I. A., Azazz, A. M. S., Abdulaziz, T. A., & Fayyad, S. (2024). Paradoxical Leadership and Employee
#   Proactive Work Behavior: Exploring the Mediating Role of Perceived Psychological Contract Fulfillment [Data set].
#   Zenodo.
# License: CC0 1.0 (Zenodo record)
# Data: "Final paradoxical leadership.xlsx", 338 hotel and travel-agency employees, items on 1-5. Three blocks named in
#   the record, one table each: paradoxical leadership (PL, 22 items), perceived psychological contract fulfilment
#   (PPCF, 7), employee proactive work behaviour (PAB, 13).
# Covariates: none in the file.
# Screens: 0 straightliners; 2 repeated answer rows (0 straightliners repeating each other, 2 with varied answers; examined, kept and pinned).
# PII: none.
# Item text: not shipped -- the deposit holds codes only.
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
URL = "https://zenodo.org/api/records/11400950/files/Final%20paradoxical%20leadership.xlsx/content"
N_ROWS = 338
EXPECTED_DUP_ROWS = 2
EXPECTED_STRAIGHTLINERS = 0
ID_COL = None
P = "elshaer_2024_"
BLOCKS = {P + "paradoxical_leadership": [f"PL_{i}" for i in range(1, 23)],
          P + "psych_contract_fulfil": [f"PPCF_{i}" for i in range(1, 8)],
          P + "proactive_work_behavior": [f"PAB_{i}" for i in range(1, 14)]}
PERMITTED = {k: [1, 2, 3, 4, 5] for k in BLOCKS}
RECODE = {}
COVS = {}
DERIVED = {}
NOT_CARRIED = {}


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
