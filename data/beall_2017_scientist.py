#!/usr/bin/env python3
# Source: https://zenodo.org/records/495653
# DOI: 10.5281/zenodo.495653
# Beall, L., Myers, T. A., Kotcher, J. E., Vraga, E. K., & Maibach, E. W. (2017). Controversy matters: Impacts of topic and solution controversy on the perceived credibility of a scientist who advocates. PLOS ONE, 12(11), e0187511. https://doi.org/10.1371/journal.pone.0187511
# Data: PLOS_ONE_Data.sav
# License: CC BY 4.0 (stated on the deposit)
# Codebook: none
# cov_topic is the issue the scientist wrote about and cov_solution the solution proposed. Word pairs are 1 to 8, first word of the pair to second, as shown; five of the nine have the poor quality first. Motives are 1 (strongly disagree) to 7 (strongly agree).
# Item text: shipped for the motives (S1 Appendix of the article, tied to the columns by the variable labels). Credibility is adapted from a published scale (McCroskey and Teven) and is not shipped.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "beall_2017_scientist")
FILES = {
    'PLOS_ONE_Data.sav': ('https://zenodo.org/api/records/495653/files/PLOS%20ONE%20Data.sav/content',
        '728d3941a190f7ae6417c163da63dff0e611d09eee9da20b1f1b0bb8716bf99f'),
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
    d = pd.read_spss(raw('PLOS_ONE_Data.sav'), convert_categoricals=False)
    assert len(d) == 2453
    d["id"] = range(1, 2454)
    d["cov_topic"] = d["Topic"].where(d["Topic"].astype(str).str.len() > 0)
    d["cov_solution"] = d["Solution"].where(d["Solution"].astype(str).str.len() > 0)
    d["cov_age"] = pd.to_numeric(d["Q46"], errors="coerce")
    d["cov_gender"] = d["Q47"].map({1: "male", 2: "female"})
    d["cov_education"] = d["Q48"]
    covs = ['cov_topic', 'cov_solution', 'cov_age', 'cov_gender', 'cov_education']
    write("beall_2017_scientist_credibility", d, [f"Q19_{i}" for i in range(1, 10)], list(range(1, 9)), covs)
    write("beall_2017_scientist_motives", d, ["Q15", "Q16", "Q17"] + [f"Q18_{i}" for i in range(12, 16)], list(range(1, 8)), covs)


if __name__ == "__main__":
    main()
