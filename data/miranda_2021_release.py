#!/usr/bin/env python3
# Source: https://doi.org/10.1371/journal.pone.0252319
# DOI: 10.1371/journal.pone.0252319
# Miranda, M. P., Costa-Lopes, R., Freitas, G., & Carvalho, C. L. (2021). Early release from prison in time of COVID-19: Determinants of unfavourable decisions towards Black prisoners. PLOS ONE, 16(5), e0252319. https://doi.org/10.1371/journal.pone.0252319
# Data: journal.pone.0252319.s003.sav
# License: CC BY 4.0 (stated in the article)
# Codebook: none
# Adults in Portugal, some working in the justice system (cov_work). Each person judged the early release of six prisoners, 1 to 7, in form A or form B: in cases 3 and 6 the forms cross the prisoner's colour with the type of crime.
# Meritocracy and equality items are 1 to 7, as given. ProD1 is a pro-dominance item in the same block as the three against equality.
# Item text: not shipped -- published scales (Preference for the Merit Principle; Social Dominance Orientation); their Portuguese wording is in the variable labels. The cases are not in the file.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "miranda_2021_release")
FILES = {
    'journal.pone.0252319.s003.sav': ('https://journals.plos.org/plosone/article/file?type=supplementary&id=10.1371/journal.pone.0252319.s003',
        'cec6e7655eb8faeece2b8123bd8270adfa6d5b9ad37b960b9e23cbb50a87fd19'),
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
    d = pd.read_spss(raw('journal.pone.0252319.s003.sav'), convert_categoricals=False)
    assert len(d) == 239
    d["id"] = range(1, 240)
    d["cov_sex"] = d["Sex"].map({1: "male", 2: "female"})
    d["cov_work"] = d["Work"].map({1: "justice system", 2: "other"})
    covs = ["cov_sex", "cov_work"]
    r = list(range(1, 8))
    write("miranda_2021_release", d, [f"Case{i}{f}" for f in "AB" for i in range(1, 7)], r, covs)
    write("miranda_2021_release_merit", d, [f"Meritocracy{i}" for i in range(1, 16)], r, covs)
    write("miranda_2021_release_equality", d, ["AntiE1", "AntiE2", "AntiE3", "ProD1"], r, covs)


if __name__ == "__main__":
    main()
