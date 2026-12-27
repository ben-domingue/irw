#!/usr/bin/env python3
# Source: https://doi.org/10.34894/0FYUXA
# DOI: 10.34894/0FYUXA
# Spiridonova, T. (2025). Cynical, but useful? A lay beliefs perspective on cynical leaders’ ability to prevent antisocial behavior at work [Data set]. DataverseNL. https://doi.org/10.34894/0FYUXA
# Data: Study_1.sav; Study_2.sav; Study_3.sav
# License: CC BY 4.0 (CC BY 4.0 on the DataverseNL record)
# Codebook: none
# Online participants in three experiments who judged a manager described as cynical or trusting: 256, 258 and 406 people. How good the manager would be at preventing antisocial and encouraging prosocial behaviour at work (8 items each, studies 1 and 2), how punitive (5) and how good at detecting deception (6) the manager would be (study 1), and expected effectiveness as a manager (4, studies 2 and 3). All 1-7.
# id is the study number followed by the row position. Study 1 names its columns Antisoc_B_ and Prosoc_B_ and study 3 Perc._Effectiveness_; the study 2 names are used. The attention check Deception_Detection_4 is left out, as is an age of 0.
# cov_condition: 0 trusting, 1 cynical.
# Item text: not shipped; the wording is in the SPSS variable labels, but most items are adapted from published scales and no permission to copy was found.
# PII: none in the file.
# id is the row position in the source file unless stated above; resp is as recorded unless stated above.

import hashlib
import os
import sys
import urllib.request

import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from irw_validate._checks import run_qc  # noqa: E402

OUT = os.path.join(ROOT, "automated_finding", "irw_output")
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "spiridonova_2025_cynical_leaders")
FILES = {
    "Study_1.sav": ("https://dataverse.nl/api/access/datafile/495212?format=original",
        "b3e098f51aaf38535120efb805a60abaefb3a99c740528382950a37f501bd858"),
    "Study_2.sav": ("https://dataverse.nl/api/access/datafile/495209?format=original",
        "777fe14c900c1401ae8f9b202a9bd5cce7ce18f18e5d177ae98fbed4ecf5df6b"),
    "Study_3.sav": ("https://dataverse.nl/api/access/datafile/495210?format=original",
        "94e00caf4ff8576e406f2fa942074f114db6f16df45d0ffa0754003829f1eaf5"),
}


def raw(name):
    """Download once, check the sha256, return the local path."""
    url, sha = FILES[name]
    os.makedirs(CACHE, exist_ok=True)
    path = os.path.join(CACHE, name)
    if not os.path.exists(path):
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (research data)"})
        with urllib.request.urlopen(req, timeout=300) as r:
            body = r.read()
        assert hashlib.sha256(body).hexdigest() == sha, name + " changed at the source"
        with open(path, "wb") as fh:
            fh.write(body)
    with open(path, "rb") as fh:
        assert hashlib.sha256(fh.read()).hexdigest() == sha, name + " changed at the source"
    return path


def write(table, wide, items, allowed, covs, undo=(), top=None, floor=100):
    """Melt `items` ({source column: item code}) and write one IRW table.

    `undo` lists item codes the deposit had reverse-coded; they are returned to the answer given (top - x).
    """
    items = items if isinstance(items, dict) else {c: c for c in items}
    x = wide[list(items) + covs].rename(columns=items).copy()
    x.insert(0, "id", wide["id"])
    long = x.melt(id_vars=["id"] + covs, value_vars=list(dict.fromkeys(items.values())), var_name="item", value_name="resp")
    long["resp"] = pd.to_numeric(long["resp"], errors="coerce")
    long = long.dropna(subset=["resp"])
    bad = ~long["resp"].isin(allowed)
    if bad.any():
        print(table, "dropped", int(bad.sum()), "cells outside the scale:", sorted(long.loc[bad, "resp"].unique())[:8])
    long = long[~bad]
    long["resp"] = long["resp"].astype(int)
    if undo:
        assert set(undo) <= set(long["item"])
        long["resp"] = long["resp"].where(~long["item"].isin(undo), top - long["resp"])
    key = ["id", "item"] + (["wave"] if "wave" in covs else [])
    long = long[["id", "item", "resp"] + covs].sort_values(key)
    assert not long.duplicated(key).any()
    assert long["id"].nunique() >= floor and long["item"].nunique() == len(set(items.values()))
    fails = [c for c in run_qc(long, permitted_values=allowed) if c.status == "fail"]
    assert not fails, fails
    os.makedirs(OUT, exist_ok=True)
    long.to_csv(os.path.join(OUT, table + ".csv"), index=False)
    print(f"{table}: {long['id'].nunique()} ids, {long['item'].nunique()} items, {len(long)} rows")


def main():
    parts = []
    for k, n, cond in ((1, 256, "Condition"), (2, 258, "Condition"), (3, 406, "Manager_Condition")):
        x = pd.read_spss(raw(f"Study_{k}.sav"), convert_categoricals=False)
        assert len(x) == n
        x = x.rename(columns=lambda c: c.replace("Antisoc_B_", "Antisocial_Behavior_").replace("Prosoc_B_", "Prosocial_Behavior_").replace("Perc._Effectiveness_", "Manager_Effectiveness_"))
        x["id"] = [f"{k}_{i}" for i in range(1, n + 1)]
        x["cov_study"], x["cov_condition"] = k, x[cond]
        x["cov_age"], x["cov_gender"], x["cov_education"] = x["Age"].where(x["Age"] > 0), x["Gender"], x["Education"]
        parts.append(x)
    d = pd.concat(parts, ignore_index=True)
    covs = ["cov_study", "cov_condition", "cov_age", "cov_gender", "cov_education"]
    seven = [1, 2, 3, 4, 5, 6, 7]
    write("spiridonova_2025_antisocial", d, [f"Antisocial_Behavior_{i}" for i in range(1, 9)], seven, covs)
    write("spiridonova_2025_prosocial", d, [f"Prosocial_Behavior_{i}" for i in range(1, 9)], seven, covs)
    write("spiridonova_2025_punitiveness", parts[0], [f"Punitiveness_{i}" for i in range(1, 6)], seven, covs[1:])
    write("spiridonova_2025_deception_detect", parts[0], [f"Deception_Detection_{i}" for i in (1, 2, 3, 5, 6, 7)], seven, covs[1:])
    write("spiridonova_2025_manager_effect", d, [f"Manager_Effectiveness_{i}" for i in range(1, 5)], seven, covs)


if __name__ == "__main__":
    main()
