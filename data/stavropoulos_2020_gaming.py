#!/usr/bin/env python3
# Source: https://doi.org/10.17026/DANS-X3E-4452
# DOI: 10.17026/DANS-X3E-4452
# Stavropoulos, V. (2020). Internet Gaming Research Group 3: Internet Gaming Disorder (IGD) Psychopathology & Culture [Data set]. DANS Data Station Social Sciences and Humanities. https://doi.org/10.17026/DANS-X3E-4452
# Data: IGRG3.sav
# License: CC0 1.0 (CC0 1.0 on the DANS Data Station Social Sciences and Humanities record)
# Codebook: none
# Adult players of online role-playing games in Australia, the USA, the UK, New Zealand and elsewhere, 1,032 people. Internet Gaming Disorder Scale short form (9, 1-5), Adult ADHD Self-Report Scale (18, 0-4), individualism and collectivism (16, 1-9) and DASS-21 (0-3).
# The IGD value labels run 0-4 (never to very often) and the data 1-5; the codes are kept as they are.
# Item text: DASS-21 shipped (SPSS variable and value labels). Not shipped for the other three, whose terms do not allow copying; their wording is in the same labels.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "stavropoulos_2020_gaming")
FILES = {
    "IGRG3.sav": ("https://ssh.datastations.nl/api/access/datafile/14190?format=original",
        "36240eaad0601b9ec213bfd12ab2e942d94c666d7268a146e52545d3f8cf03e2"),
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
    d = pd.read_spss(raw("IGRG3.sav"), convert_categoricals=False)
    assert len(d) == 1032
    d["id"] = range(1, 1033)
    d["cov_country"], d["cov_gender"], d["cov_age"], d["cov_education"] = d["COUNTRY"], d["Gender"], d["Age"], d["Education"]
    covs = ["cov_country", "cov_gender", "cov_age", "cov_education"]
    write("stavropoulos_2020_igds9", d, [f"IGD_Q{i}" for i in range(1, 10)], [1, 2, 3, 4, 5], covs)
    write("stavropoulos_2020_asrs", d, [f"ADHD_Q{i}" for i in range(1, 19)], [0, 1, 2, 3, 4], covs)
    write("stavropoulos_2020_culture", d, [f"CULTURE_Q{i}" for i in range(1, 17)], list(range(1, 10)), covs)
    write("stavropoulos_2020_dass21", d, [f"DASS_Q{i}" for i in range(1, 22)], [0, 1, 2, 3], covs)


if __name__ == "__main__":
    main()
