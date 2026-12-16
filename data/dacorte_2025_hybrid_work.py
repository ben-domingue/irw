#!/usr/bin/env python3
# Source: https://researchdata.up.ac.za/articles/dataset/Identifying_how_virtual_work_demands_influenced_work_family_conflict_and_employees_overall_psychological_well-being/30190033
# DOI: 10.25403/upresearchdata.30190033.v2 (data)
#   Da Corte, S., & Koekemoer, E. (2025). Identifying how virtual work demands influenced work-family conflict and
#   employees' overall psychological well-being [Data set]. University of Pretoria.
# License: CC BY 4.0 (DataCite record)
# Data: one Qualtrics workbook (sheet hybrid_changed), 480 South African hybrid or remote employees, -999 = missing.
#   Shipped, one table each: work-family conflict time / strain / behaviour (WFCT, WFCS, WFCB; Carlson et al.'s three
#   forms, 3 items each, 1-5); life satisfaction (SWLS, 1-7); stress and anxiety (DASS, DASA: the DASS-21 stress and
#   anxiety items, 7 each, stored 1-4); resilience (RES, 6 items 1-5, the Brief Resilience Scale layout, items 2, 4, 6
#   marked _R and stored reverse-scored -- each correlates positively with the rest); technostress creators overload
#   (OV, 5), invasion (IN, 4), complexity (CO, 5), insecurity (NS, 5), uncertainty (UN, 4), 1-5, Tarafdar et al.'s
#   item counts. The record's description names virtual work demands, work-family conflict, life satisfaction, stress
#   and anxiety.
#   Left out, abbreviations not defined in the deposit: TC, WC, EM, SR (the virtual work demand blocks, presumably),
#   soc, TI, JS, TP, SDE, PAC, PAA, PAM, SE.
# Covariates: none named (Source, a 1-5 code, is not explained).
# Screens: 0 straightliners and 0 repeated answer rows over the shipped items; one row has no shipped answer, so 479
#   respondents appear (the record's N = 479).
# PII: none.
# Item text: not shipped -- the deposit holds codes only.
import io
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
URL = "https://ndownloader.figshare.com/files/58425886"
N_ROWS = 480
EXPECTED_DUP_ROWS = 0
EXPECTED_STRAIGHTLINERS = 0
ID_COL = None
P = "dacorte_2025_"
BLOCKS = {P + "wfc_time": ["WFCT1", "WFCT2", "WFCT3"], P + "wfc_strain": ["WFCS1", "WFCS2", "WFCS3"],
          P + "wfc_behaviour": ["WFCB1", "WFCB2", "WFCB3"], P + "swls": [f"SWLS{i}" for i in range(1, 6)],
          P + "dass_stress": [f"DASS{i}" for i in range(1, 8)], P + "dass_anxiety": [f"DASA{i}" for i in range(1, 8)],
          P + "resilience": ["RES1", "RES2_R", "RES3", "RES4_R", "RES5", "RES6_R"],
          P + "techno_overload": [f"OV{i}" for i in range(1, 6)],
          P + "techno_invasion": [f"IN{i}" for i in range(1, 5)],
          P + "techno_complexity": [f"CO{i}" for i in range(1, 6)],
          P + "techno_insecurity": [f"NS{i}" for i in range(1, 6)],
          P + "techno_uncertainty": [f"UN{i}" for i in range(1, 5)]}
PERMITTED = {k: ([1, 2, 3, 4, 5, 6, 7] if k.endswith("swls") else [1, 2, 3, 4] if "dass" in k else [1, 2, 3, 4, 5])
             for k in BLOCKS}
RECODE = {}
COVS = {}
DERIVED = {}
NOT_CARRIED = {"Source": "1-5 code, not explained"}
LEFT_OUT = r"^(TC_|WC_|EM_|SR_|soc|TI_|JS|TP|SDE|PAC_|PAA_|PAM_|SE)\d"


def load():
    d = pd.read_excel(io.BytesIO(get(URL)), sheet_name="hybrid_changed")
    d = d.replace(-999, float("nan"))
    for c in d.columns:
        if re.match(LEFT_OUT, c):
            NOT_CARRIED[c] = "abbreviation not defined in the deposit"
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
