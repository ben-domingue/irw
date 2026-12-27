#!/usr/bin/env python3
# Source: https://figshare.com/articles/dataset/Social_Media_Interaction_Psychological_Ownership_and_Consumer_Engagement_Dataset/31332637
# DOI: 10.6084/m9.figshare.31332637
# Yin, Y., Han, C., & Chen, Y. (2026). The effect of social media interaction on consumer engagement: The role of psychological ownership. PLOS ONE, 21(7), e0353292. https://doi.org/10.1371/journal.pone.0353292
# Data: figshare_data.sav
# License: CC BY 4.0 (stated on the deposit)
# Codebook: none
# The letters are the variable labels of the file. Three items of the questionnaire (C3, E1) are not in the file.
# Item text: not shipped -- the scales are adapted from published ones, with no grant found; the variable labels are codes only.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "yin_2026_socialmedia")
FILES = {
    'figshare_data.sav': ('https://ndownloader.figshare.com/files/61877866',
        'a33c50e31b6d5fcf26fd73f531304b9dc484cdf81f4e19d7adfcbb3196d40e88'),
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
    d = pd.read_spss(raw('figshare_data.sav'), convert_categoricals=False)
    assert len(d) == 590
    d["id"] = range(1, 591)
    d["cov_gender_code"] = d["Q9"]
    d["cov_age_band"] = d["Q10"]
    d["cov_income"] = d["Q11"]
    covs = ['cov_gender_code', 'cov_age_band', 'cov_income']
    write("yin_2026_socialmedia_consumers", d, ["Q5_Row1", "Q5_Row2", "Q5_Row3", "Q5_Row4"], list(range(1, 6)), covs)
    write("yin_2026_socialmedia_seller", d, ["Q5_Row5", "Q5_Row6", "Q5_Row7", "Q5_Row8"], list(range(1, 6)), covs)
    write("yin_2026_socialmedia_engagement", d, ["Q6_Row1", "Q6_Row2", "Q6_Row4", "Q6_Row5", "Q6_Row6", "Q6_Row7", "Q6_Row8", "Q6_Row10", "Q6_Row11", "Q6_Row12", "Q6_Row13", "Q6_Row14", "Q6_Row15", "Q6_Row16"], list(range(1, 6)), covs)
    write("yin_2026_socialmedia_ownership", d, ["Q7_Row1", "Q7_Row2", "Q7_Row3", "Q7_Row4", "Q7_Row5"], list(range(1, 6)), covs)
    write("yin_2026_socialmedia_leaders", d, ["Q8_Row1", "Q8_Row2", "Q8_Row3", "Q8_Row4", "Q8_Row5", "Q8_Row6"], list(range(1, 6)), covs)


if __name__ == "__main__":
    main()
