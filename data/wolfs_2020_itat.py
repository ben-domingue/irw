#!/usr/bin/env python3
# Source: https://doi.org/10.17026/DANS-Z9E-ME73
# DOI: 10.17026/DANS-Z9E-ME73
# Wolfs, Z. (2020). Implicit Tonal Ability Test: Reliability and Validity [Data set]. DANS Data Station Social Sciences and Humanities. https://doi.org/10.17026/DANS-Z9E-ME73
# Data: Processed_Data_ITAT.sav
# License: CC BY-NC 4.0 (CC BY-NC 4.0 on the DANS Data Station Social Sciences and Humanities record)
# Codebook: README.txt
# Children aged 6 to 12 at two Dutch primary schools, 233 people. Implicit Tonal Ability Test, 49 listening items scored 0/1.
# cov_test_version is the version (order of items) taken. The file states that 0 is wrong and 1 is right.
# Item text: not shipped; the items are sound clips. The SPSS variable labels name the notes and the task.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "wolfs_2020_itat")
FILES = {
    "Processed_Data_ITAT.sav": ("https://ssh.datastations.nl/api/access/datafile/211377?format=original",
        "b333fb2966030d21d024e271fd0df037583a1be7a9cc8da7d717af7fc9f460dd"),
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
    d = pd.read_spss(raw("Processed_Data_ITAT.sav"), convert_categoricals=False)
    assert len(d) == 233 and d["ID"].is_unique
    d["id"] = range(1, 234)
    d["cov_age"], d["cov_gender"], d["cov_school_type"], d["cov_grade"], d["cov_test_version"], d["cov_music_education"] = d["Age"], d["Gender"], d["School"], d["Grade"], d["ITAT_version"], d["Music_Education_Ordinal"]
    write("wolfs_2020_itat", d, [f"ITAT{i:02d}_right_wrong" for i in range(1, 50)], [0, 1], ["cov_age", "cov_gender", "cov_school_type", "cov_grade", "cov_test_version", "cov_music_education"])


if __name__ == "__main__":
    main()
