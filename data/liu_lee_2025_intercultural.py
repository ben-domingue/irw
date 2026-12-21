#!/usr/bin/env python3
# Source: https://figshare.com/articles/dataset/Enhancing_intercultural_competence_through_self-efficacy_grit_and_informal_digital_learning_of_English/30446192
# DOI: 10.6084/m9.figshare.30446192 (data)
#   Liu, J., & Lee, J. S. (2025). Enhancing intercultural competence through self-efficacy, grit, and informal digital
#   learning of English [Data set]. figshare.
# License: CC BY 4.0 (DataCite record for the figshare DOI; the figshare API returns no licence)
# Data: "416.sav", 416 Chinese university English learners, items on 1-5 (strongly disagree - strongly agree; the
#   .sav carries bilingual English/Chinese item wording as variable labels). Twelve blocks, one table each, named from
#   the variable labels: L2 self-efficacy (SE), grit perseverance of effort (GRIT) and consistency of interest
#   (GRITIN), receptive (RIA) and productive (PIA) informal digital learning of English, willingness to communicate
#   (WTC), intercultural knowledge of self (KS) and of others (KO), intercultural attitudes (Q36-Q38 "Willingness to
#   ..."), skills of cultural mediation (CMS) and of cultural gain (CGS), intercultural awareness (Q48-Q50
#   "Realizing ...").
# Covariates: gender, grade, age, completion time in seconds.
# Screens: 2 straightliners; 1 repeated answer row (1 straightliners repeating each other, 0 with varied answers; examined, kept and pinned). The "index" column repeats across survey batches
#   (304 distinct values for 416 rows), so the row number is the id.
# PII: none. Q5 (free-text daily hours of digital English activity) is left out.
# Item text: not shipped -- the English wording is in the .sav variable labels.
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
URL = "https://ndownloader.figshare.com/files/59049797"
N_ROWS = 416
EXPECTED_DUP_ROWS = 1
EXPECTED_STRAIGHTLINERS = 2
ID_COL = None
P = "liu_lee_2025_"
BLOCKS = {P + "l2_self_efficacy": [f"SE{i}" for i in range(1, 5)],
          P + "grit_effort": [f"GRIT{i}" for i in range(1, 5)],
          P + "grit_interest": [f"GRITIN{i}" for i in range(1, 5)],
          P + "idle_receptive": [f"RIA{i}" for i in range(1, 5)],
          P + "idle_productive": [f"PIA{i}" for i in range(1, 5)],
          P + "willingness_communicate": [f"WTC{i}" for i in range(1, 5)],
          P + "ic_knowledge_self": ["KS1", "KS2", "KS3"], P + "ic_knowledge_other": ["KO1", "KO2", "KO3"],
          P + "ic_attitudes": ["Q36", "Q37", "Q38"], P + "ic_mediation_skills": [f"CMS{i}" for i in range(1, 7)],
          P + "ic_gain_skills": ["CGS1", "CGS2", "CGS3"], P + "ic_awareness": ["Q48", "Q49", "Q50"]}
PERMITTED = {k: [1, 2, 3, 4, 5] for k in BLOCKS}
RECODE = {}
COVS = {"Q1": ("cov_gender", {1: "female", 2: "male"}), "Q2": ("cov_grade", None),
        "Q3": ("cov_age", {1: 18, 2: 19, 3: 20, 4: 21, 5: 22, 6: 23, 7: 24}),
        "totalseconds": ("cov_completion_time_s", None)}
DERIVED = {"totalvalue": "total score", **{c: "exact copy of Q36-Q38 / Q48-Q50" for c in ["AT1", "AT2", "AT3", "AW1", "AW2", "AW3"]}}
NOT_CARRIED = {"index": "per-batch row number, not unique", "Q4": "first exposure to English (single item)",
               "Q5": "free-text hours of digital English activity"}


def load():
    import tempfile
    import pyreadstat
    with tempfile.NamedTemporaryFile(suffix=".sav") as f:
        f.write(get(URL))
        f.flush()
        d, _ = pyreadstat.read_sav(f.name)
    for c in ["Q1", "Q2", "Q3"]:
        d[c] = d[c].astype("Int64")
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
