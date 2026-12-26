#!/usr/bin/env python3
# Source: https://journals.plos.org/plosone/article?id=10.1371/journal.pone.0356797
# DOI: 10.1371/journal.pone.0356797
# He, C., & Bernarte, R. P. (2026). Service quality and repurchase intention in Chinese live commerce: The mediating role of trust and the moderating effect of generational differences. PLOS One, 21(8), e0356797. https://doi.org/10.1371/journal.pone.0356797
# Data: pone.0356797.s001.sav
# License: CC BY 4.0 (stated on the deposit)
# Codebook: none
# Chinese live-commerce shoppers, 600 people: 300 aged 18-24 and 300 aged 55 or older. Five scales of 4 items, 1-7, one table each.
# Averages, standardized scores and products are left out; so is the region.
# Item text: shipped -- English wording from the article's Table 1 (CC BY 4.0), by item number. The survey was given in China.
# PII: none in the file.
# id is the row position in the source file unless stated above; resp is as recorded unless stated above.

import hashlib
import os
import sys
import urllib.request

import pandas as pd
import pyreadstat

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from irw_validate._checks import run_qc  # noqa: E402

OUT = os.path.join(ROOT, "automated_finding", "irw_output")
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "he_2026_live_commerce")
FILES = {
    'pone.0356797.s001.sav': ('https://ndownloader.figshare.com/files/67867853',
        '58becb5d300bf36f944beee54ad3607c4c14dfc8e796075b39d454ccb211041e'),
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
    d, _ = pyreadstat.read_sav(raw("pone.0356797.s001.sav"))
    assert len(d) == 600
    d["id"] = range(1, 601)
    d["cov_gender"] = d["Gender"].map({1: "male", 2: "female"})
    d["cov_age_group"] = d["GD"].map({1: "18-24", 2: "55 or older"})
    for p, name in [('SP', 'streamer_professionalism'), ('IE', 'interactive_experience'), ('AS', 'aftersales_support'), ('CT', 'trust'), ('RI', 'repurchase_intention')]:
        write("he_2026_" + name, d, [f"{p}{i}" for i in range(1, 5)], [1, 2, 3, 4, 5, 6, 7], ["cov_gender", "cov_age_group"])


if __name__ == "__main__":
    main()
