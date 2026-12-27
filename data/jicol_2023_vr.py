#!/usr/bin/env python3
# Source: https://doi.org/10.1371/journal.pone.0280390
# DOI: 10.1371/journal.pone.0280390
# Jicol, C., Cheng, H. Y., Petrini, K., & O’Neill, E. (2023). A predictive model for understanding the role of emotion for the formation of presence in virtual reality. PLOS ONE, 18(3), e0280390. https://doi.org/10.1371/journal.pone.0280390
# Data: journal.pone.0280390.s001.xlsx
# License: CC BY 4.0 (stated in the article)
# Codebook: none
# 126 people in a virtual reality experiment with seven groups of 18 (cov_group). The Big Five items are as answered, not turned round. The sheet on presence has a heading over each set but no names for the single questions, so they are numbered in the order of the sheet.
# Item text: not shipped -- published questionnaires (Big Five Inventory; the presence questions of Egan et al. 2016 and of University College London).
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "jicol_2023_vr")
FILES = {
    'journal.pone.0280390.s001.xlsx': ('https://journals.plos.org/plosone/article/file?type=supplementary&id=10.1371/journal.pone.0280390.s001',
        '0defad46653888fdbe28f0d39742b9c75eb983a717a23c51b14d81bc7c74331e'),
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
    d = pd.read_excel(raw('journal.pone.0280390.s001.xlsx'), sheet_name='Personality')
    assert len(d) == 126
    d["id"] = range(1, 127)
    d["cov_group"] = d["Q19"]
    write("jicol_2023_vr_bfi", d, [f"Q1_{i}" for i in range(1, 45)], [1, 2, 3, 4, 5], ["cov_group"])
    p = pd.read_excel(raw(list(FILES)[0]), sheet_name="Presence")
    assert len(p) == 126 and p.shape[1] == 18 and p["Q12"].is_unique
    assert list(p.columns).index("Egan et al., 2016") == 5 and list(p.columns).index("UCL") == 14
    p["id"] = p["Q12"].map(dict(zip(d["Q8"], d["id"])))
    assert p["id"].notna().all()
    p["cov_group"] = p["Q43"]
    write("jicol_2023_vr_presence", p, {p.columns[4 + i]: f"Egan_{i}" for i in range(1, 10)}, list(range(1, 8)), ["cov_group"])
    write("jicol_2023_vr_presence_ucl", p, {p.columns[13 + i]: f"UCL_{i}" for i in range(1, 4)}, list(range(1, 8)), ["cov_group"])


if __name__ == "__main__":
    main()
