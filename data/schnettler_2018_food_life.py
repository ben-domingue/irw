#!/usr/bin/env python3
# Source: https://doi.org/10.3389/fpsyg.2018.01013.s001
# DOI: 10.3389/fpsyg.2018.01013.s001
# Schnettler, B., Miranda-Zapata, E., Grunert, K. G., Lobos, G., Denegri, M., & Hueche, C. (2018). Weight Fluctuation and Diet Concern Negatively Affect Food-Related Life Satisfaction in Chilean Male and Female Adolescents. PLOS ONE, 9(None), 1013. https://doi.org/10.3389/fpsyg.2018.01013
# Data: egatively_Affect_Food-Related_Life_Satisfaction_in_Chilean_Male_and_Female_Adolescents.XLS
# License: CC BY 4.0 (stated on the deposit)
# Codebook: none
# Satisfaction answers run 1 to 6, restraint 1 to 5. The codes of sex, family type and income group are not explained in the file and are not used.
# Item text: not shipped -- published scales with no grant found; the file has item codes only.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "schnettler_2018_food_life")
FILES = {
    'egatively_Affect_Food-Related_Life_Satisfaction_in_Chilean_Male_and_Female_Adolescents.XLS': ('https://ndownloader.figshare.com/files/12248753',
        '5623a88899d2df8ee0588397909efb1d093f5a482be4199a9b59746a1ea2f2a4'),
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
    d = pd.read_excel(raw('egatively_Affect_Food-Related_Life_Satisfaction_in_Chilean_Male_and_Female_Adolescents.XLS'), engine="xlrd")
    assert len(d) == 470
    d["id"] = range(1, 471)
    d["cov_age"] = d["HA1"]
    d["cov_household_size"] = d["Number of family members"]
    covs = ['cov_age', 'cov_household_size']
    write("schnettler_2018_food_life_swfol", d, [f"HA7.{i}" for i in range(1, 6)], list(range(1, 7)), covs)
    write("schnettler_2018_food_life_swfal", d, [f"HA9.{i}" for i in range(1, 6)], list(range(1, 7)), covs)
    write("schnettler_2018_food_life_restraint", d, [f"HA11.{i}" for i in range(1, 11)], list(range(1, 6)), covs)
    write("schnettler_2018_food_life_swls", d, [f"HA12.{i}" for i in range(1, 6)], list(range(1, 7)), covs)


if __name__ == "__main__":
    main()
