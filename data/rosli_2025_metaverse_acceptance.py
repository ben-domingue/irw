#!/usr/bin/env python3
# Source: https://zenodo.org/records/14950708
# DOI: 10.5281/zenodo.14950708 (data)
#   Rosli, M. S. (2025). Dataset on the Study of Metaverse Acceptance among University Students by Dr. Mohd Shafie
#   Rosli [Data set]. Zenodo.
# License: CC BY 4.0 (Zenodo record)
# Data: one workbook, 215 Malaysian university students, items on 1-5. Eleven blocks, one table each, named from the
#   deposited instrument where it names them: perceived usefulness (PU), perceived ease of use (PEU), attitude (AT),
#   behavioural intention (BI), future learning intention (FLI1, FL2, FL3), hedonic motivation (HM), technology trust
#   (TT), perceived enjoyment (PE), PPC (not named in the instrument), anticipated benefits (AB), technology optimism
#   (TO). The data hold more items in some blocks than the instrument lists (e.g. PU5, PEU6, HM4-6).
# Covariates: age, gender, year of study, course major (gender and major stored as codes, labels not given).
# Screens: 27 straightliners; 26 repeated answer rows (24 straightliners repeating each other, 2 with varied answers; examined, kept and pinned).
# PII: none.
# Item text: not shipped -- the instrument .docx lists wording for most but not all items.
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
URL = ("https://zenodo.org/api/records/14950708/files/Dataset%20-%20Study%20on%20Metaverse%20Acceptance%20by%20Dr."
       "%20Mohd%20Shafie%20Rosli.xlsx/content")
N_ROWS = 215
EXPECTED_DUP_ROWS = 26
EXPECTED_STRAIGHTLINERS = 27
ID_COL = None
P = "rosli_2025_"
BLOCKS = {P + "perceived_usefulness": [f"PU{i}" for i in range(1, 7)],
          P + "perceived_ease_of_use": [f"PEU{i}" for i in range(1, 7)],
          P + "attitude": [f"AT{i}" for i in range(1, 5)],
          P + "behavioural_intention": [f"BI{i}" for i in range(1, 7)],
          P + "future_learning_intent": ["FLI1", "FL2", "FL3"],
          P + "hedonic_motivation": [f"HM{i}" for i in range(1, 7)],
          P + "technology_trust": [f"TT{i}" for i in range(1, 6)],
          P + "perceived_enjoyment": [f"PE{i}" for i in range(1, 5)],
          P + "ppc": [f"PPC{i}" for i in range(1, 5)],
          P + "anticipated_benefits": [f"AB{i}" for i in range(1, 5)],
          P + "technology_optimism": [f"TO{i}" for i in range(1, 5)]}
PERMITTED = {k: [1, 2, 3, 4, 5] for k in BLOCKS}
RECODE = {}
COVS = {"Age": ("cov_age", None), "Gender": ("cov_gender_code", None), "Year of Study": ("cov_year_of_study", None),
        "Course Major": ("cov_course_major_code", None)}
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
