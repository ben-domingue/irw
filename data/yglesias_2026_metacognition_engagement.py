#!/usr/bin/env python3
# Source: https://figshare.com/articles/dataset/_/32670012
# DOI: 10.6084/m9.figshare.32670012 (data, version 5)
#   Yglesias-Alva LA, Meregildo-Gomez R, Mas-Sandoval HG, Aguilar-Armas HM, Arbulu M, Estrada-Yglesias LM,
#   Arambulo-Zapata WJ, Rodriguez-Mendoza P (2026). Metacognition and Academic Engagement: The Mediating Role of
#   Critical Thinking Disposition in University Students [Data set]. figshare. (No article located, 2026-12-22.)
# License: CC BY 4.0 (DataCite record of the DOI; the figshare API returned an empty licence field on 2026-12-22)
# Data: Database.xlsx, 1,195 university students in Trujillo, Peru, one row each. Three instruments, one table each:
#   M1-M12 metacognitive strategies (self-awareness M1-4, self-regulation M5-8, evaluation M9-12), 1-5;
#   P1-P11 critical thinking disposition (P1-5 and P6-11 are the two subscales the file totals separately), 1-5;
#   E1-E17 academic engagement (vigor, dedication, absorption; the 17-item work engagement scale for students),
#   stored 1-7 and shipped as stored. `item` is the source column name.
# Covariates: gender (1 = men, 2 = women, from the deposit's analysis_script.py). `Area` is an unlabelled 1/2 code
#   and is not carried, nor are the two study-cycle columns and the 13 total and mean columns.
# Screens: no straightliners; 5 repeated answer rows over the 40 items (1,195 rows), left in. Item means and
#   inter-item correlations vary across items (within-scale mean r .39-.50).
# PII: none; 0 text columns (all 57 columns are numeric).
# Item text: not shipped -- the workbook holds codes only; the wording is in Supplementary_Material_S1.docx of the
#   deposit (Spanish), and the three scales are adapted third-party instruments, rights not checked.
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
URL = "https://ndownloader.figshare.com/files/72270151"
N_ROWS = 1195
EXPECTED_DUP_ROWS = 5
EXPECTED_STRAIGHTLINERS = 0
ID_COL = None
P = "yglesias_2026_"
BLOCKS = {P + "metacognition": [f"M{i}" for i in range(1, 13)],
          P + "critical_thinking": [f"P{i}" for i in range(1, 12)],
          P + "engagement": [f"E{i}" for i in range(1, 18)]}
PERMITTED = {P + "metacognition": [1, 2, 3, 4, 5], P + "critical_thinking": [1, 2, 3, 4, 5],
             P + "engagement": [1, 2, 3, 4, 5, 6, 7]}
RECODE = {}
COVS = {"Gender": ("cov_gender", {1: "male", 2: "female"})}
DERIVED = {}
TOTALS = ["Total Metacognition", "Total_self-awareness", "Total_self-regulation", "Total_evaluation", "Thinking_C",
          "Aperture_C", "Questionnaire_R", "Total_Engagement", "Total_Vigor", "Total_dedication", "Total_absorption",
          "Critical_aperture", "Critical_questioning"]
NOT_CARRIED = {"Area": "unlabelled 1/2 code", "Cycle": "study cycle, not documented in the workbook",
               "Cycle_group": "grouped study cycle", **{c: "scale or subscale total" for c in TOTALS}}


def load():
    return pd.read_excel(io.BytesIO(get(URL)), sheet_name="Database")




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
