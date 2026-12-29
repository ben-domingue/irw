#!/usr/bin/env python3
# Source: https://doi.org/10.1371/journal.pone.0256916
# DOI: 10.1371/journal.pone.0256916
# Burghardt, J., & Sprung, M. (2021). Gender effects on outcomes of psychosomatic rehabilitation are reduced. PLOS ONE, 16(8), e0256916. https://doi.org/10.1371/journal.pone.0256916
# Data: journal.pone.0256916.s001.sav
# License: CC BY 4.0 (stated in the article)
# Codebook: none
# 4,074 stays of patients in a psychosomatic rehabilitation clinic in Germany; answers at admission (wave 1) and discharge (wave 2). Some got the 53-item list (BSCL), others the 90-item one (SCL-90).
# The answers are 1 to 5 in the file; 0 marks a missing answer and is dropped. Dates of admission and discharge are not kept.
# Item text: not shipped -- published questionnaires (BSCL, SCL-90, WHOQOL-BREF); the file has item numbers only.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "burghardt_2021_psyrehab")
FILES = {
    'journal.pone.0256916.s001.sav': ('https://journals.plos.org/plosone/article/file?type=supplementary&id=10.1371/journal.pone.0256916.s001',
        '959451215ec55870f66360c34ce2d1c8d442ebe2387e5f3e9feaf498e80e6547'),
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
    d = pd.read_spss(raw('journal.pone.0256916.s001.sav'), convert_categoricals=False)
    assert len(d) == 4074
    d["id"] = range(1, 4075)
    d["cov_sex"] = d["Sex"].map({1: "male", 2: "female"})
    d["cov_age_group"] = d["age_groups_3_WHO"].map({0: "up to 35", 1: "35-55", 2: "older than 55"})
    for name, stem, n in (("bscl", "BSC", 53), ("scl90", "SCL_90", 90), ("whoqol", "QOL", 26)):
        parts = []
        for w in (1, 2):
            cols = {f"t{w}_{stem}_{i:02d}": f"{stem}_{i:02d}" for i in range(1, n + 1)}
            x = d[["id", "cov_sex", "cov_age_group"] + list(cols)].rename(columns=cols)
            x["wave"] = w
            parts.append(x)
        x = pd.concat(parts, ignore_index=True)
        write("burghardt_2021_psyrehab_" + name, x, [f"{stem}_{i:02d}" for i in range(1, n + 1)], [1, 2, 3, 4, 5], ["wave", "cov_sex", "cov_age_group"])


if __name__ == "__main__":
    main()
