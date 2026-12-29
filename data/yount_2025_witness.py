#!/usr/bin/env python3
# Source: https://doi.org/10.1371/journal.pone.0320014
# DOI: 10.1371/journal.pone.0320014
# Yount, K. M., Durr, R., Neogy, S., & Cheong, Y. F. (2025). Engaging boys as “Structured Allies” to prevent gender-based violence against girls: Results from the CARE Tipping Point Initiative in Nepal. PLOS ONE, 20(5), e0320014. https://doi.org/10.1371/journal.pone.0320014
# Data: journal.pone.0320014.s005.dta
# License: CC BY 4.0 (stated in the article)
# Codebook: none
# 1,143 boys of 12 to 16 in Nepal, before (wave 1) and after (wave 2) a community programme. Has the boy ever seen another boy do each of 13 things to a girl, yes 1 or no 0. The 14th box is not one of the 13 acts that the authors count and is not used.
# 58 boys with no poverty score at the end have zeros in every box of the second survey; their second survey is dropped. Some family numbers occur twice; each row is a boy.
# The file numbers the three arms of the trial without naming them (cov_arm_code).
# Item text: not shipped -- the file has box numbers only.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "yount_2025_witness")
FILES = {
    'journal.pone.0320014.s005.dta': ('https://journals.plos.org/plosone/article/file?type=supplementary&id=10.1371/journal.pone.0320014.s005',
        'c9f714c3f4e424e250793aa6d2008d7e7dcb642c087796275d0d7dce7818ab17'),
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
    d = pd.read_stata(raw('journal.pone.0320014.s005.dta'), convert_categoricals=False)
    assert len(d) == 1143
    d["id"] = range(1, 1144)
    d["cov_arm_code"] = d["studyarm"].astype(int)
    d["cov_age"] = d["age_bsl_c"]
    covs = ["cov_arm_code", "cov_age"]
    items = [f"witness{i}" for i in range(1, 14)]
    parts = []
    for w, t in ((1, "bsl"), (2, "edl")):
        x = d[["id"] + covs + [f"witness___{i}_{t}" for i in range(1, 14)]].copy()
        x.columns = ["id"] + covs + items
        x["wave"] = w
        if t == "edl":
            out = d["ppi_edl"].isna()
            assert out.sum() == 58 and (x.loc[out, items] == 0).all().all(), out.sum()
            x = x[~out]
        parts.append(x)
    write("yount_2025_witness", pd.concat(parts, ignore_index=True), items, [0, 1], ["wave"] + covs)


if __name__ == "__main__":
    main()
