#!/usr/bin/env python3
# Source: https://doi.org/10.6084/m9.figshare.30121708
# DOI: 10.6084/m9.figshare.30121708
# Liu, H. (2025). Optimizing Coach-Athlete Relationships: How Team Identification, Emotional Intelligence, and Age Influence the Effects of Perceived Coach Behavior [Data set]. figshare. https://doi.org/10.6084/m9.figshare.30121708
# Data: data.sav
# License: CC BY 4.0 (stated on the deposit)
# Codebook: none
# 581 athletes from provincial teams in China. All items 1-5: perceived coach behaviour (a1-a30), team identification (Bb1-Bb6),
# emotional intelligence (c1-c16), coach-athlete relationship (f1-f11). Subscale totals are left out.
# Many athletes give one answer to a whole block. cov_repeated_row marks later rows that repeat an earlier row's answers to all items of the tables below.
# Item text: not shipped -- item codes only.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "liu_2025_coach_athlete")
FILES = {
    'data.sav': ('https://ndownloader.figshare.com/files/57940342',
        'a99627a46c72fcaa9c13e8dd4c021ff0a685d53ab3989730840b23d371e361dc'),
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
    import pyreadstat
    d, _ = pyreadstat.read_sav(raw("data.sav"))
    assert len(d) == 581
    d = d.copy()
    d["id"] = range(1, 582)
    d["cov_gender"] = d["gender"].map({1: "male", 2: "female"})
    d["cov_age"] = d["age"]
    d["cov_sport_type"] = d["Groups_individuals"].map({1: "individual", 2: "team"})
    sets = {"coach_behavior": [f"a{i}" for i in range(1, 31)], "team_identification": [f"Bb{i}" for i in range(1, 7)],
            "emotional_intelligence": [f"c{i}" for i in range(1, 17)], "coach_athlete_relationship": [f"f{i}" for i in range(1, 12)]}
    ALL = [c for cols in sets.values() for c in cols]
    d["cov_repeated_row"] = repeated(d, ALL)
    for name, cols in sets.items():
        write(f"liu_2025_{name}", d, cols, [1, 2, 3, 4, 5], ["cov_gender", "cov_age", "cov_sport_type", "cov_repeated_row"])


if __name__ == "__main__":
    main()
