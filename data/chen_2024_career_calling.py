#!/usr/bin/env python3
# Source: https://doi.org/10.3389/fmed.2024.1418879.s003
# DOI: 10.3389/fmed.2024.1418879.s003
# Chen, J., Liu, H., & Wang, J. (2024). The effect of career calling on medicine students’ learning engagement: chain mediation roles of career decision self-efficacy and career adaptability [Data set]. Frontiers. https://doi.org/10.3389/fmed.2024.1418879.s003
# Data: Table_2.xlsx
# License: CC BY 4.0 (stated on the deposit)
# Codebook: none
# 173 medical students of vocational colleges in China. Covariate codes have no key in the file and are given as recorded. The two career calling items, the time taken and the totals are not used.
# Item text: not shipped -- the file has item codes only; published scales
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "chen_2024_career_calling")
FILES = {
    'Table_2.xlsx': ('https://ndownloader.figshare.com/files/50830032',
        'c0484991bd80585522c8c8d25f631bc34230c12af88cb18594b050b5490dd3c9'),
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
    d = pd.read_excel(raw("Table_2.xlsx"))
    assert len(d) == 173
    d["id"] = range(1, 174)
    names = {3: "gender", 4: "major", 5: "grade", 6: "origin", 7: "high_school_type", 8: "own_choice_of_major", 9: "father_education", 10: "mother_education"}
    d = d.rename(columns={d.columns[i - 1]: "cov_" + b for i, b in names.items()})
    covs = ["cov_" + b for b in names.values()]
    for name, code, k in (("engagement", "LE", 17), ("adaptability", "CA", 24), ("decision_efficacy", "CDSE", 25)):
        write("chen_2024_career_" + name, d, [f"{code}{i:02d}" for i in range(1, k + 1)], [1, 2, 3, 4, 5], covs)


if __name__ == "__main__":
    main()
