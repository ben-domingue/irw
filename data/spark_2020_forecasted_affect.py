#!/usr/bin/env python3
# Source: https://osf.io/3yhrz
# DOI: none (the OSF project osf.io/3yhrz has no DOI)
# Spark, A., & O'Connor, P. (2020). Extraversion rather than neuroticism is the dominant trait predictor of forecasted affect in relation to social situations (data files) [Data set]. OSF. https://osf.io/3yhrz
# Data: study_1.csv, study_2.csv
# License: CC BY 4.0 (stated on the deposit)
# Codebook: Variable_Book.xlsx
# Two studies with the same items (cov_study). Adjectives that describe extraversion or neuroticism, and the feelings people expect in social situations. The files store Shy, Quiet, Withdrawn, Relaxed and Unenvious reversed (the scale scores E and N are the plain means of the stored columns); they are returned to the answer given as 6 minus the value. Bashful is left out: it is not part of E, and nothing shows whether it was reversed.
# Item text: shipped (the item codes are the adjectives themselves; Variable_Book.xlsx names the scale range).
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "spark_2020_forecasted_affect")
FILES = {
    'study_1.csv': ('https://osf.io/download/huj5f/',
        '364d6e257776269bea60a03c068084714a6eef5f94ca3868d3cf77ad79dc81e3'),
    'study_2.csv': ('https://osf.io/download/2xyc8/',
        '76ece92f706eb0539dd61fd19cd4bee28dfd49afee626e43b42d12cf72b4188d'),
}


def raw(name):
    """Download once, check the sha256, return the local path."""
    url, sha = FILES[name]
    os.makedirs(CACHE, exist_ok=True)
    path = os.path.join(CACHE, name)
    if not os.path.exists(path):
        req = urllib.request.Request(url, headers={"User-Agent": "irw-pipeline/1.0"})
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
    parts = []
    for study in (1, 2):
        d = pd.read_csv(raw(f"study_{study}.csv"))
        d["id"] = [f"{study}_{i}" for i in range(1, len(d) + 1)]
        d["cov_study"] = study
        parts.append(d)
    d = pd.concat(parts, ignore_index=True)
    d["cov_age"] = pd.to_numeric(d["Age"], errors="coerce")
    d["cov_gender"] = d["Gender"].map({1: "male", 2: "female"})
    covs = ["cov_study", "cov_age", "cov_gender"]
    c = list(d.columns)
    items = [i for i in c[c.index("Shy"):c.index("Unenvious") + 1] if i != "Bashful"]
    write("spark_2020_trait_adjectives", d, items, [1, 2, 3, 4, 5], covs, undo=["Shy", "Quiet", "Withdrawn", "Relaxed", "Unenvious"], top=6)
    write("spark_2020_forecasted_affect", d, [i for i in c if i.startswith("AFB_")], [1, 2, 3, 4, 5], covs)


if __name__ == "__main__":
    main()
