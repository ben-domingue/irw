#!/usr/bin/env python3
# Source: https://zenodo.org/records/25061983
# DOI: 10.5281/zenodo.25061983
# Woropay-Kubalewska, N. A., Stolarski, M., Kopeć, C., Kowalczyk, D., & Gorgol-Waleriańczyk, J. (2026). Data and analysis code for: Chronotype stereotypes may shape moral judgment in a pilot experiment with Polish adults [Data set]. Zenodo. https://doi.org/10.5281/zenodo.25061983
# Data: data.csv
# License: CC BY 4.0 (stated on the deposit)
# Codebook: https://zenodo.org/api/records/25061983/files/codebook.csv/content
# Polish adults, 332 people, randomised to one of three vignettes about Anna; cov_condition says whether she is described neutrally, as a morning type or as an evening type.
# moral_judgment: 9 statements about Anna, 1 strongly disagree to 5 strongly agree, as answered. csm: Composite Scale of Morningness, 13 items, scored points, higher is more morning-oriented.
# cov_outlier marks the 14 people the authors left out of their main analysis.
# Item text: shipped for moral_judgment (codebook.csv, Polish and English); csm held -- a published scale with no terms found.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "woropaykubalewska_2026_chronotype")
FILES = {
    'data.csv': ('https://zenodo.org/api/records/25061983/files/data.csv/content',
        'aa1de39ff4f1e59a77f20448a68bc2dce46c554f9907085a76f79fcd78b26799'),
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
    d = pd.read_csv(raw("data.csv"), sep=";", encoding="utf-8-sig")
    assert len(d) == 332 and d["ID"].is_unique
    d["id"] = d["ID"]
    d["cov_condition"] = d["CONDITION"].map({1: "neutral", 2: "morning target", 3: "evening target"})
    d["cov_age"] = d["AGE"]
    d["cov_gender"] = d["SEX"].map({1: "female", 2: "male", 3: "other"})
    d["cov_outlier"] = d["OUTLIER"]
    write("woropaykubalewska_2026_moral_judgment", d, [f"MJ{i:02d}" for i in range(1, 10)], [1, 2, 3, 4, 5],
          ["cov_condition", "cov_gender", "cov_age", "cov_outlier"])
    write("woropaykubalewska_2026_csm", d, [f"CSM{i:02d}" for i in range(1, 14)], [1, 2, 3, 4, 5], ["cov_gender", "cov_age"])


if __name__ == "__main__":
    main()
