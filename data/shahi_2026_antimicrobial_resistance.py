#!/usr/bin/env python3
# Source: https://doi.org/10.6084/m9.figshare.32538540
# DOI: 10.6084/m9.figshare.32538540
# Shahi, M. K. (2026). Raw data of KAP questionnaire on community of Kathmandu Valley [Data set]. figshare. https://doi.org/10.6084/m9.figshare.32538540
# Data: Minimal_data_set.xlsx
# License: CC BY 4.0 (stated on the deposit)
# Codebook: https://journals.plos.org/plosone/article/file?type=supplementary&id=10.1371/journal.pone.0362863.s001
# Residents of the Kathmandu Valley, 574 people. Antimicrobial resistance survey: 11 attitude and 9 practice statements.
# resp is 1 completely disagree, 2 disagree, 3 agree, 4 completely agree; "Do not know" is left out as missing.
# The 12 knowledge statements (true, false, do not know) are left out: the deposit has no answer key.
# cov_repeated_row marks later rows that repeat an earlier row's answers to all 32 statements.
# Item text: shipped -- Nepali and English from the article's S1 Table, by question number.
# PII: none; district and municipality are not carried over.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "shahi_2026_antimicrobial_resistance")
FILES = {
    'Minimal_data_set.xlsx': ('https://ndownloader.figshare.com/files/65175408',
        'eeb021b046572e63f0ead6fb460bb89e0397f4fc3b08fc234644f2ec6190c876'),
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
    d = pd.read_excel(raw("Minimal_data_set.xlsx"))
    assert len(d) == 574 and d["SN"].is_unique
    d["id"] = d["SN"]
    d["cov_gender"] = d["15_Sex"].str.strip().str.lower()
    d["cov_age_group"] = d["14_Age_CAT"].str.strip()
    cols = [c for c in d.columns if c.split("_")[0] in {f"{s}{i}" for s, n in ((2, 12), (3, 11), (4, 9)) for i in range(1, n + 1)}]
    assert len(cols) == 32
    low = d[cols].apply(lambda s: s.str.strip().str.lower())
    codes = low.apply(lambda s: s.astype("category").cat.codes)
    d["cov_repeated_row"] = repeated(codes, cols)
    scale = {"completely disagree": 1, "disagree": 2, "agree": 3, "completely agree": 4}
    att, pra = cols[12:23], cols[23:]
    assert set(low[att + pra].stack().unique()) <= set(scale) | {"do not know"}
    d[att + pra] = low[att + pra].apply(lambda s: s.map(scale))
    covs = ["cov_gender", "cov_age_group", "cov_repeated_row"]
    write("shahi_2026_amr_attitude", d, att, [1, 2, 3, 4], covs)
    write("shahi_2026_amr_practice", d, pra, [1, 2, 3, 4], covs)


if __name__ == "__main__":
    main()
