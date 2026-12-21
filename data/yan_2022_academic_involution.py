#!/usr/bin/env python3
# Source: https://frontiersin.figshare.com/articles/dataset/Table_2_Influence_of_anxiety_on_university_students_academic_involution_behavior_during_COVID-19_pandemic_Mediating_effect_of_cognitive_closure_needs_xlsx/21228479
# DOI: 10.3389/fpsyg.2022.1005708 (article); data 10.3389/fpsyg.2022.1005708.s002
#   Yan, D., Zhang, H., Guo, S., & Zeng, W. (2022). Influence of anxiety on university students' academic involution
#   behavior during COVID-19 pandemic: Mediating effect of cognitive closure needs. Frontiers in Psychology, 13.
# License: CC BY 4.0 (figshare record)
# Data: Table 2 workbook, 402 Chinese university students. Row 1 names the scales over the item columns; four tables:
#   - generalized anxiety (B1-B7, 0-3; the GAD-7 format);
#   - perceived stress (C1-C10, 0-4). Row 1 labels C and D both "Brief need for closure scale"; C has the PSS-10's
#     ten items on 0-4 and the file's summary columns include "Perceived stress", so C is taken as perceived stress;
#   - need for cognitive closure (D1-D15, 1-6; the 15-item brief NFC format);
#   - academic involution behaviour (E1-E15, 1-6).
#   The COVID-19 perceived-risk block (A1-A7) is left out: its items barely correlate (mean inter-item r = .07).
# Covariates: gender, career goals (clear/unclear), campus management (closed/not), graduation grade (yes/no).
# Screens: 0 straightliners; 2 repeated answer rows (0 straightliners repeating each other, 2 with varied answers; examined, kept and pinned).
# PII: none.
# Item text: not shipped -- the workbook holds codes only.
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
URL = "https://ndownloader.figshare.com/files/37649462"
N_ROWS = 402
EXPECTED_DUP_ROWS = 2
EXPECTED_STRAIGHTLINERS = 0
ID_COL = "id"
P = "yan_2022_"
BLOCKS = {P + "anxiety": [f"B{i}" for i in range(1, 8)], P + "perceived_stress": [f"C{i}" for i in range(1, 11)],
          P + "need_for_closure": [f"D{i}" for i in range(1, 16)],
          P + "academic_involution": [f"E{i}" for i in range(1, 16)]}
PERMITTED = {P + "anxiety": [0, 1, 2, 3], P + "perceived_stress": [0, 1, 2, 3, 4],
             P + "need_for_closure": [1, 2, 3, 4, 5, 6], P + "academic_involution": [1, 2, 3, 4, 5, 6]}
RECODE = {}
COVS = {"X1": ("cov_gender", {1: "male", 2: "female"}), "X3": ("cov_career_goals", {0: "clear", 1: "unclear"}),
        "X4": ("cov_closed_management", {0: "closed", 1: "not closed"}),
        "X2": ("cov_graduation_grade", {0: "no", 1: "yes"})}
DERIVED = {c: "scale or subscale score" for c in ["xynj", "xynj1", "xynj2", "xynj3", "gzfx", "gzqx", "qxjl", "gzyl",
                                                  "rzbh", "rzbh1", "rzbh2", "rzbh3", "rzbh4", "rzbh5"]}
NOT_CARRIED = {f"A{i}": "COVID-19 perceived-risk item (block left out, see header)" for i in range(1, 8)}


def load():
    d = pd.read_excel(io.BytesIO(get(URL)), header=1)
    d = d.loc[:, ~d.columns.astype(str).str.startswith("Unnamed")]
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
