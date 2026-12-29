#!/usr/bin/env python3
# Source: https://figshare.com/articles/Conspiracy_Study_1_and_2/10008092
# DOI: 10.6084/m9.figshare.10008092
# Drinkwater, K. G., Dagnall, N., Denovan, A., & Neave, N. (2020). Psychometric assessment of the Generic Conspiracist Beliefs Scale. PLOS ONE, 15(3), e0230365. https://doi.org/10.1371/journal.pone.0230365
# Data: Dataset1.sav, Study_2_Consp.sav
# License: CC BY 4.0 (stated on the deposit)
# Codebook: none
# Two studies in the United Kingdom, 794 and 421 people (cov_study). Generic Conspiracist Beliefs Scale, 15 items, 1 to 5, in both. Study 2 also has rational-experiential thinking (10 items, 1 to 5), reality testing (20 items, 1 to 5) and cognitive insight (15 items, 1 to 4).
# The panel's participant code is replaced by the row position; country of birth is not used.
# Item text: not shipped -- published scales with no grant found; the files have item codes only.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "drinkwater_2020_gcbs")
FILES = {
    'Dataset1.sav': ('https://ndownloader.figshare.com/files/18050054',
        'fc34ea3a6cf462f51f5d729369c843aa599e8e1098b5a4eaec9665c966847c55'),
    'Study_2_Consp.sav': ('https://ndownloader.figshare.com/files/18050060',
        '9cadc93ee31fe93ca0e161449ca0da78f84a59a79f1004cf3ef9a96ca9ca5005'),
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
    a = pd.read_spss(raw("Dataset1.sav"), convert_categoricals=False)
    b = pd.read_spss(raw([n for n in FILES if n != "Dataset1.sav"][0]), convert_categoricals=False)
    assert len(a) == 794 and len(b) == 421
    a = a.rename(columns={**{f"BRO{i}": f"GCBS_{i}" for i in range(1, 16)}, "AGE": "Age", "GENDER": "Gender"})
    a["cov_study"], b["cov_study"] = 1, 2
    d = pd.concat([a, b], ignore_index=True)
    d["id"] = range(1, 1216)
    d["cov_age"] = d["Age"]
    d["cov_gender"] = d["Gender"].map({1: "male", 2: "female", 3: "other"})
    write("drinkwater_2020_gcbs", d, [f"GCBS_{i}" for i in range(1, 16)], [1, 2, 3, 4, 5], ["cov_study", "cov_age", "cov_gender"])
    b = d[d["cov_study"] == 2]
    write("drinkwater_2020_rei", b, [f"REI_{i}" for i in range(1, 11)], [1, 2, 3, 4, 5], ["cov_age", "cov_gender"])
    write("drinkwater_2020_reality_testing", b, [f"IPO_RT_{i}" for i in range(1, 21)], [1, 2, 3, 4, 5], ["cov_age", "cov_gender"])
    write("drinkwater_2020_bcis", b, [f"BCIS_{i}" for i in range(1, 16)], [1, 2, 3, 4], ["cov_age", "cov_gender"])


if __name__ == "__main__":
    main()
