#!/usr/bin/env python3
# Source: https://doi.org/10.5061/dryad.3j9kd51tc
# DOI: 10.5061/dryad.3j9kd51tc
# Frantz, C., Bushkin, L., & O'Keefe, D. (2024). Evaluating the usefulness of Protection Motivation Theory for predicting climate change mitigation behavioral intentions among a US sample of climate change deniers and acknowledgers [Data set]. Dryad. https://doi.org/10.5061/dryad.3j9kd51tc
# Data: data.csv
# License: CC0 1.0 (stated on the deposit)
# Codebook: metadata file of the deposit
# Seven studies on messages about climate change in the United States; 3,774 people. Threat: only studies 1, 2 and 7, where all four questions have the eight answers the metadata file lists; in the other studies some or all of them run from 1 to 6. Efficacy: all studies; 32 answers of 7 in studies 3 and 6 are not in the metadata file, which lists 1 to 6, and are dropped.
# Item text: shipped (metadata file)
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "frantz_2024_climate_threat_efficacy")
FILES = {
    'data.csv': ('https://datadryad.org/api/v2/files/3517256/download',
        'd89a90a60ec812a2900ed760e8e8add59101dcadf0fca78c3178ee35df2ff072'),
}


def raw(name):
    """Download once (Dryad needs an API token in DRYAD_TOKEN), check the sha256, return the local path."""
    url, sha = FILES[name]
    os.makedirs(CACHE, exist_ok=True)
    path = os.path.join(CACHE, name)
    if not os.path.exists(path):
        req = urllib.request.Request(url, headers={"User-Agent": "irw-pipeline/1.0", "Authorization": "Bearer " + os.environ["DRYAD_TOKEN"]})
        with urllib.request.urlopen(req, timeout=1200) as r:
            body = r.read()
        assert hashlib.sha256(body).hexdigest() == sha, name + " changed at the source"
        with open(path, "wb") as fh:
            fh.write(body)
    with open(path, "rb") as fh:
        assert hashlib.sha256(fh.read()).hexdigest() == sha, name + " changed at the source"
    return path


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
    d = pd.read_csv(raw("data.csv"), low_memory=False)
    assert len(d) == 3774
    d["id"] = range(1, 3775)
    d["cov_study"] = d["Study"]
    d["cov_condition"] = d["ConditionCombined"].map({0: "control", 1: "efficacy boosting", 2: "threat boosting", 3: "threat and efficacy boosting", 4: "threat reducing"})
    d["cov_gender"] = pd.to_numeric(d["gender_binary"], errors="coerce").map({1: "male", 2: "female"})
    d["cov_climate_belief"] = pd.to_numeric(d["humangwbelief"], errors="coerce").map({0: "no climate change or caused by nature", 1: "caused by human"})
    covs = ["cov_study", "cov_condition", "cov_gender", "cov_climate_belief"]
    write("frantz_2024_climate_threat", d[d["Study"].isin([1, 2, 7])].copy(), ["p_severity", "c_severity", "p_vulnerability", "c_vulnerability"], [1, 2, 3, 4, 5, 6, 7, 8], covs)
    write("frantz_2024_climate_efficacy", d, ["p_per_efficacy", "p_res_efficacy", "c_per_efficacy", "c_res_efficacy"], [1, 2, 3, 4, 5, 6], covs)


if __name__ == "__main__":
    main()
