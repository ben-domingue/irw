#!/usr/bin/env python3
# Source: https://figshare.com/articles/_A_cigarette_a_day_keeps_the_goodies_away_Smokers_show_automatic_approach_tendencies_for_smoking_but_not_for_food_related_stimuli/1207988
# DOI: 10.6084/m9.figshare.1207988
# Machulska, A., Zlomuzica, A., Adolph, D., Rinck, M., & Margraf, J. (2015). “A Cigarette a Day Keeps the Goodies Away”: Smokers Show Automatic Approach Tendencies for Smoking—But Not for Food-Related Stimuli. PLOS ONE, 10(2), e0116464. https://doi.org/10.1371/journal.pone.0116464
# Data: data_A_cigarette_a_day_keeps_the_goodies_away....sav
# License: CC BY 4.0 (stated on the deposit)
# Codebook: none
# 139 people. 1 is the good end of each pair and 7 the bad end. One answer of 6.75 is dropped. The second set of columns (ZZ) is the same answers on another scale.
# Item text: shipped (value labels of the file, both ends of each word pair).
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "machulska_2015_smoking")
FILES = {
    'data_A_cigarette_a_day_keeps_the_goodies_away....sav': ('https://ndownloader.figshare.com/files/1721989',
        'd73a93cc51e899fd1a0d5454db8bd56cd9bd1e58b271024f761ff1fc5d0b2f3d'),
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
    d = pd.read_spss(raw('data_A_cigarette_a_day_keeps_the_goodies_away....sav'), convert_categoricals=False)
    assert len(d) == 139
    d["id"] = range(1, 140)
    d["cov_smoker"] = d["Rauchstatus"].map({0: "no", 1: "yes"})
    d["cov_age"] = d["Alter"]
    d["cov_gender"] = d["Geschlecht"].map({0: "male", 1: "female"})
    covs = ['cov_smoker', 'cov_age', 'cov_gender']
    write("machulska_2015_smoking", d, ["gut", "gesund", "sexy", "angenehm", "harmlos", "gesellig", "glamourös", "beruhigend"], list(range(1, 8)), covs)


if __name__ == "__main__":
    main()
