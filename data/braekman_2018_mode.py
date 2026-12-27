#!/usr/bin/env python3
# Source: https://doi.org/10.1371/journal.pone.0197434
# DOI: 10.1371/journal.pone.0197434
# Braekman, E., Berete, F., Charafeddine, R., Demarest, S., Drieskens, S., Gisle, L., Molenberghs, G., Tafforeau, J., Van der Heyden, J., & Van Hal, G. (2018). Measurement agreement of the self-administered questionnaire of the Belgian Health Interview Survey: Paper-and-pencil versus web-based mode. PLOS ONE, 13(5), e0197434. https://doi.org/10.1371/journal.pone.0197434
# Data: journal.pone.0197434.s001.xlsx
# License: CC BY 4.0 (stated in the article)
# Codebook: none
# 149 employees filled in the same questionnaire twice, two weeks apart: once on the web and once on paper. wave 1 is the first time and wave 2 the second; cov_mode is the form used and cov_order the group.
# In the file, columns that end in p are the paper form. Group 1 (74 people) had the web form first, group 2 (75) the paper form.
# Cells with a negative number are missing and are dropped.
# Item text: not shipped -- the scales are published ones (GHQ-12, SCL-90-R, SF-36 vitality) and the file holds codes only.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "braekman_2018_mode")
FILES = {
    'journal.pone.0197434.s001.xlsx': ('https://journals.plos.org/plosone/article/file?type=supplementary&id=10.1371/journal.pone.0197434.s001',
        'aa01d0a69a5c34906151a41d8bec746e6cbc62d1a297ec6a5389c741460adc14'),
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
    d = pd.read_excel(raw('journal.pone.0197434.s001.xlsx'))
    assert len(d) == 149 and d["group"].value_counts().to_dict() == {1: 74, 2: 75}
    d["id"] = range(1, 150)
    scales = {
        "ghq12": ([f"wb{i:02d}" for i in range(1, 13)], 1, 4),
        "scl90r": ([f"sl01{i:02d}" for i in range(1, 31)], 1, 5),
        "vitality": ([f"wb13{i:02d}" for i in range(1, 5)], 1, 5),
    }
    every = [c for v in scales.values() for c in v[0]]
    rows = []
    for mode, tail, first in (("web", "", 1), ("paper", "p", 2)):
        x = d[["id", "group"] + [c + tail for c in every]].copy()
        x.columns = ["id", "group"] + every
        x["wave"] = x["group"].eq(first).map({True: 1, False: 2})
        x["cov_mode"] = mode
        rows.append(x)
    d = pd.concat(rows, ignore_index=True)
    d["cov_order"] = d["group"].map({1: "web first", 2: "paper first"})
    for name, (items, lo, hi) in scales.items():
        write("braekman_2018_mode_" + name, d, items, list(range(lo, hi + 1)), ["wave", "cov_mode", "cov_order"])


if __name__ == "__main__":
    main()
