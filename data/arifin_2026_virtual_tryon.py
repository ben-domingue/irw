#!/usr/bin/env python3
# Source: https://zenodo.org/records/24367979
# DOI: 10.5281/zenodo.24367979
# Arifin, C., & Princes, E. (2026). Analysis of the Influence of AR Virtual Try-On Feature Quality on Continuance Intention through Perceived Value and User Satisfaction in Fashion Products on Digital Shopping Platforms [Data set]. Zenodo. https://doi.org/10.5281/zenodo.24367979
# Data: rceived_Value_and_User_Satisfaction_in_Fashion_Products_on_Digital_Shopping_Platforms_LAST_FILE.xlsx
# License: CC BY 4.0 (stated on the deposit)
# Codebook: none
# 400 users of augmented-reality virtual try-on. All items 1-5, no demographics. The deposit has codes only. PV perceived value, US user satisfaction and
# CI continuance intention follow from its title; SQ, IQ, VQ and VC are the feature-quality blocks (21 items) and stay together, since VQ and VC are not explained.
# Item text: not shipped -- item codes only.
# PII: none in the file.
# id is the row position in the source file unless stated above; resp is as recorded unless stated above.

import hashlib
import os
import sys
import urllib.request

import pandas as pd
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from irw_validate._checks import run_qc  # noqa: E402

OUT = os.path.join(ROOT, "automated_finding", "irw_output")
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "arifin_2026_virtual_tryon")
FILES = {
    'rceived_Value_and_User_Satisfaction_in_Fashion_Products_on_Digital_Shopping_Platforms_LAST_FILE.xlsx': ('https://zenodo.org/api/records/24367979/files/Analysis%20of%20the%20Influence%20of%20AR%20Virtual%20Try-On%20Feature%20Quality%20on%20Continuance%20Intention%20through%20Perceived%20Value%20and%20User%20Satisfaction%20in%20Fashion%20Products%20on%20Digital%20Shopping%20Platforms_LAST%20FILE.xlsx/content',
        '812b694b7180ebddf9b402752004b20442669eff029926b32e09e8741838e316'),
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
    d = pd.read_excel(raw('rceived_Value_and_User_Satisfaction_in_Fashion_Products_on_Digital_Shopping_Platforms_LAST_FILE.xlsx'))
    assert d.shape == (400, 36)
    d["id"] = range(1, 401)
    pick = lambda *stems: [c for c in d.columns if re.fullmatch("(" + "|".join(stems) + r")\d+", c)]
    sets = {"feature_quality": pick("SQ", "IQ", "VQ", "VC"), "perceived_value": pick("PV"), "user_satisfaction": pick("US"), "continuance_intention": pick("CI")}
    assert sum(map(len, sets.values())) == 36
    for name, cols in sets.items():
        write(f"arifin_2026_{name}", d, cols, [1, 2, 3, 4, 5], [])


if __name__ == "__main__":
    main()
