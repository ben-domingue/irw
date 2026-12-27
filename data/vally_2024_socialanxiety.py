#!/usr/bin/env python3
# Source: https://doi.org/10.1371/journal.pone.0313243
# DOI: 10.1371/journal.pone.0313243
# Vally, Z., Shah, H., Varga, S., Hassan, W., Kashakesh, M., Albreiki, W., & Helmy, M. (2024). An internet-delivered acceptance and commitment therapy program for anxious affect, depression, and wellbeing: A randomized, parallel, two-group, waitlist-controlled trial in a Middle Eastern sample of college students. PLOS ONE, 19(12), e0313243. https://doi.org/10.1371/journal.pone.0313243
# Data: journal.pone.0313243.s002.xlsx
# License: CC BY 4.0 (stated in the article)
# Codebook: none
# 129 students, before (wave 1) and after (wave 2). The file does not say which of the two groups had the intervention, so the group is kept as a covariate with its code. A few 0s in the AAQ-II after the trial are outside its range and are dropped. The two day counts of the Sheehan scale are not used.
# Item text: not shipped -- codes only; published instruments.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "vally_2024_socialanxiety")
FILES = {
    'journal.pone.0313243.s002.xlsx': ('https://journals.plos.org/plosone/article/file?type=supplementary&id=10.1371/journal.pone.0313243.s002',
        'd521ae486e10f3af551801cad6fb4adfc06338443a9ca407bc2771205f4d332e'),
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
    d = pd.read_excel(raw('journal.pone.0313243.s002.xlsx'))
    d.columns = [str(c).strip() for c in d.columns]
    d = d.rename(columns={"PSOT_SIAS5": "POST_SIAS5"})
    assert len(d) == 129
    d["id"] = range(1, 130)
    d["cov_group"] = d["INTERVENTION"]
    d["cov_age"] = d["AGE"]
    scales = {
        'sias': ([f"SIAS{i}" for i in range(1, 21)], 0, 4),
        'gad': ([f"GAD{i}" for i in range(1, 9)], 0, 3),
        'dass_depression': ([f"DASS{i}" for i in range(1, 8)], 0, 3),
        'wellbeing': ([f"WAR{i}" for i in range(1, 8)], 1, 5),
        'disability': ([f"SHEE{i}" for i in range(1, 4)], 0, 10),
        'aaq': ([f"AAQ{i}" for i in range(1, 8)], 1, 7),
        'valued_living': ([f"VL{i}" for i in range(1, 21)], 1, 10),
    }
    every = [c for v in scales.values() for c in v[0]]
    covs = ['cov_group', 'cov_age']
    rows = []
    for w, tag in ((1, ""), (2, "POST_")):
        x = d[["id"] + covs + [tag + c for c in every]].copy()
        x.columns = ["id"] + covs + every
        x["wave"] = w
        rows.append(x)
    d = pd.concat(rows, ignore_index=True)
    covs = ["wave"] + covs
    for name, (items, lo, hi) in scales.items():
        write("vally_2024_socialanxiety_" + name, d, items, list(range(lo, hi + 1)), covs)


if __name__ == "__main__":
    main()
