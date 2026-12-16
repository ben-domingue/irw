#!/usr/bin/env python3
# Source: https://plos.figshare.com/articles/dataset/Thai_psychiatrists_and_burnout_A_national_survey/12167784
# DOI: 10.1371/journal.pone.0230204
#   Nimmawitt, N., Wannarit, K., & Pariwatcharakul, P. (2020). Thai psychiatrists and burnout: A national survey.
#   PLOS ONE, 15(4), e0230204.
# License: CC BY 4.0 (PLOS supplementary data)
# Data: "pone.0230204.s004.xlsx", sheet "MBI&PCI", 227 rows of Thai psychiatrists and psychiatry residents, one row each
#   under two header rows. Thai Maslach Burnout Inventory, 22 items on 0-6 (never - every day), one table; Thai
#   Proactive Coping Inventory, 26 items on 1-4 (not true - very true) in the four parts the questionnaire (S1/S2
#   File) names, one table each: goal setting and proactive coping (1.1-1.14), strategic planning (2.1-2.4),
#   emotional support seeking (3.1-3.5), avoidance (4.1-4.3). Negatively worded PCI items are left as answered.
# Covariates: none. The demographics sit on another sheet with no respondent id to join on.
# Screens: two consecutive data rows (spreadsheet rows 192-193) are identical on all 48 answers; the second is
#   dropped as a double entry, leaving 226. After that, no straightliners and no
#   repeated answer rows.
# PII: none.
# Item text: not shipped -- held. The Thai wording is in S1 File (English titles only in S2 File); MBI is blocked and
#   PCI held in the rights register.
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
URL = "https://ndownloader.figshare.com/files/22372584"
N_ROWS = 226
EXPECTED_DUP_ROWS = 0
EXPECTED_STRAIGHTLINERS = 0
ID_COL = None
P = "nimmawitt_2020_"
PCI = {"pci_proactive": (1, 14), "pci_strategic_planning": (2, 4), "pci_emotional_support": (3, 5),
       "pci_avoidance": (4, 3)}
BLOCKS = {P + "mbi": [f"MBI{i}" for i in range(1, 23)],
          **{P + k: [f"PCI{s}_{i}" for i in range(1, n + 1)] for k, (s, n) in PCI.items()}}
PERMITTED = {k: [1, 2, 3, 4] for k in BLOCKS}
PERMITTED[P + "mbi"] = [0, 1, 2, 3, 4, 5, 6]
RECODE = {}
COVS = {}
DERIVED = {}
NOT_CARRIED = {}


def load():
    d = pd.read_excel(io.BytesIO(get(URL)), sheet_name="MBI&PCI", header=None)
    d = d.iloc[2:, :48].reset_index(drop=True)
    d.columns = [f"MBI{i}" for i in range(1, 23)] + [f"PCI{s}_{i}" for s, (_, n) in
                                                   zip((1, 2, 3, 4), PCI.values()) for i in range(1, n + 1)]
    f = d.fillna(-9)
    repeat = (f == f.shift()).all(axis=1)
    assert repeat.sum() == 1, repeat.sum()
    return d[~repeat].reset_index(drop=True)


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
