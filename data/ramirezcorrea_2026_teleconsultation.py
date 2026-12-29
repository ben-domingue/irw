#!/usr/bin/env python3
# Source: https://zenodo.org/records/23065858
# DOI: 10.5281/zenodo.23065858
# Ramirez-Correa, P. (2026). Beyond the Average User: Unobserved Heterogeneity in Teleconsultation Continuance Intention in Chile [Data set]. Zenodo.
# Data: Teleconsultation_Chile_dataset.xlsx
# License: CC BY 4.0 (Zenodo record)
# Codebook: none
# Adults in Chile who used teleconsultation, 388 people. All items 1-5.
#   utaut                  pe1-4, ee1-4, si1-3, fc1-4, bi1-3: performance and effort expectancy, social influence, conditions, intention
#   tech_readiness         opt1-4, inn1-4, dis1-4, ins1-4: optimism, innovativeness, discomfort, insecurity
#   health_consciousness   hc1-11
#   self_efficacy          teleconsultation_self_efficacy_1-4
#   computer_anxiety       computer_anxiety_1-4
#   susceptibility         perceived_susceptibility_1-6
# Education, insurance and socioeconomic status are deposited as numbers without a key and are not carried over.
# Item text: not shipped -- no item wording in the deposit.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "ramirezcorrea_2026_teleconsultation")
FILES = {
    "Teleconsultation_Chile_dataset.xlsx": ("https://zenodo.org/api/records/23065858/files/Teleconsultation_Chile_dataset.xlsx/content",
        "6cd25a8917cd897b1234e06c76e559578b83359f4b48cab9ff1f1819fbd81441"),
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


def repeated(d, cols):
    """1 for a later row that repeats an earlier row's answers to all of `cols` (3 or more distinct values)."""
    x = d[cols].apply(pd.to_numeric, errors="coerce")
    return (x.duplicated() & (x.nunique(axis=1) >= 3) & (x.notna().sum(axis=1) >= 20)).astype(int)


def write(table, wide, items, allowed, covs, undo=(), top=None):
    """Melt `items` ({source column: item code}) and write one IRW table.

    `undo` lists item codes the deposit had reverse-coded; they are returned to the answer given (top - x).
    """
    items = items if isinstance(items, dict) else {c: c for c in items}
    x = wide[list(items) + covs].rename(columns=items).copy()
    x.insert(0, "id", wide["id"])
    long = x.melt(id_vars=["id"] + covs, value_vars=list(items.values()), var_name="item", value_name="resp")
    long["resp"] = pd.to_numeric(long["resp"], errors="coerce")
    long = long.dropna(subset=["resp"])
    bad = ~long["resp"].isin(allowed)
    if bad.any():
        print(table, "dropped", int(bad.sum()), "cells outside", allowed)
    long = long[~bad]
    long["resp"] = long["resp"].astype(int)
    if undo:
        assert set(undo) <= set(long["item"])
        long["resp"] = long["resp"].where(~long["item"].isin(undo), top - long["resp"])
    long = long[["id", "item", "resp"] + covs].sort_values(["id", "item"] + (["wave"] if "wave" in covs else []))
    assert not long.duplicated(["id", "item"] + (["wave"] if "wave" in covs else [])).any()
    assert long["id"].nunique() >= 100 and long["item"].nunique() == len(items)
    fails = [c for c in run_qc(long, permitted_values=allowed) if c.status == "fail"]
    assert not fails, fails
    os.makedirs(OUT, exist_ok=True)
    long.to_csv(os.path.join(OUT, table + ".csv"), index=False)
    print(f"{table}: {long['id'].nunique()} ids, {long['item'].nunique()} items, {len(long)} rows")


def main():
    d = pd.read_excel(raw("Teleconsultation_Chile_dataset.xlsx"))
    assert len(d) == 388 and d["participant_id"].is_unique
    d["id"] = range(1, len(d) + 1)
    d["cov_age"] = d["age_years"]
    covs = ["cov_age"]
    utaut = [f"{p}{i}" for p, k in (("pe", 4), ("ee", 4), ("si", 3), ("fc", 4), ("bi", 3)) for i in range(1, k + 1)]
    tri = [f"{p}{i}" for p in ("opt", "inn", "dis", "ins") for i in range(1, 5)]
    blocks = [("utaut", utaut), ("tech_readiness", tri), ("health_consciousness", [f"hc{i}" for i in range(1, 12)]),
              ("self_efficacy", [f"teleconsultation_self_efficacy_{i}" for i in range(1, 5)]),
              ("computer_anxiety", [f"computer_anxiety_{i}" for i in range(1, 5)]),
              ("susceptibility", [f"perceived_susceptibility_{i}" for i in range(1, 7)])]
    d["cov_repeated_row"] = repeated(d, [c for _, cols in blocks for c in cols])
    if d["cov_repeated_row"].any():
        print("repeated rows", int(d["cov_repeated_row"].sum()))
        covs.append("cov_repeated_row")
    for table, cols in blocks:
        write("ramirezcorrea_2026_" + table, d, cols, [1, 2, 3, 4, 5], covs)


if __name__ == "__main__":
    main()
