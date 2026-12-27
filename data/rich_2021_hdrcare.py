#!/usr/bin/env python3
# Source: https://doi.org/10.1371/journal.pone.0258815
# DOI: 10.1371/journal.pone.0258815
# Rich, R. K., Jimenez, F. E., Bohacek, C., Moore, A., Heithoff, A. J., Conley, D. M., & Brittin, J. (2021). The HDR CARE Scale, Inpatient Version: A validated survey instrument to measure environmental affordance for nursing tasks in inpatient healthcare settings. PLOS ONE, 16(10), e0258815. https://doi.org/10.1371/journal.pone.0258815
# Data: journal.pone.0258815.s006.xlsx
# License: CC BY 4.0 (stated in the article)
# Codebook: https://journals.plos.org/plosone/article/file?type=supplementary&id=10.1371/journal.pone.0258815.s006
# 357 staff members, Qualtrics survey; the response code of Qualtrics is replaced by the row. Year of joining, race and free answers are not kept.
# One item (collab_eff_confusion) is worded the other way round and is not turned around.
# Item text: shipped for the HDR CARE Scale, satisfaction, space and finding the way (sheet "Variables" of the file). Not shipped for collaboration, team coordination and job satisfaction, taken from published scales with no grant found; their wording is in the same sheet.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "rich_2021_hdrcare")
FILES = {
    'journal.pone.0258815.s006.xlsx': ('https://journals.plos.org/plosone/article/file?type=supplementary&id=10.1371/journal.pone.0258815.s006',
        '18320108b0f632920db9d0105124a5c7b66f15eb7a2a767817f15e80c0c9f602'),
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
    d = pd.read_excel(raw('journal.pone.0258815.s006.xlsx'))
    assert len(d) == 357
    d["id"] = range(1, 358)
    d["cov_age"] = d["age"]
    d["cov_hospital"] = d["hosp"]
    covs = ["cov_age", "cov_hospital"]
    for name, start, n in (("care", "care_", 9), ("satisfaction", "pce_sat_", 3), ("space", "space_", 4), ("wayfinding", "way_", 3), ("collaboration", "collab_exp_", 12), ("communication", "collab_eff_", 4), ("jobsat", "jobsat_", 10)):
        items = [c for c in d.columns if c.startswith(start)]
        assert len(items) == n, (name, items)
        write("rich_2021_hdrcare_" + name, d, items, [1, 2, 3, 4, 5], covs)


if __name__ == "__main__":
    main()
