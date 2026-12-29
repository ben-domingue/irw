#!/usr/bin/env python3
# Source: https://figshare.mq.edu.au/articles/dataset/33766777
# DOI: 10.25949/33766777
# Paper: Beckwith (2026), Life Events and Change in Homeownership Motivation: A Three-Wave Panel Study, Macquarie University.
# Data: merged_data_all.rds
# License: CC BY 4.0
# Codebook: https://api.figshare.com/v2/file/download/68592733
# UK adults who do not own a home, 546 people in up to three waves. Attitudes to owning,
# importance of features of owning and renting, perceived control, family, peer and society norms,
# intention, and attitudes to homes as consumption and as investment, all 1-5 and as answered.
# Later waves asked a subset of the first wave's items and the column numbers keep the first
# wave's numbering (the wave 2 attitudes are numbers 1, 3, 4, 5, 7 and so on).
# Consumption, investment and society-norm items were asked in wave 1 only. The event-appraisal
# blocks, asked only of people who had each event, are not carried.
# The norm columns are renamed from family_norm_1 to norm_family_1, and so on.
# Item text: not shipped -- the deposit's variable list describes the composites, not the items.
# PII: no names, contact details, dates or locations in the file.
# id is the row position in the source file; resp is as recorded unless stated above.

import hashlib
import os
import re
import sys
import urllib.request

import pandas as pd
import pyreadr

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from irw_validate._checks import run_qc  # noqa: E402

OUT = os.path.join(ROOT, "automated_finding", "irw_output")
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "beckwith_2026_homeownership")
FILES = {
    "merged_data_all.rds": ("https://api.figshare.com/v2/file/download/72460936",
        "967ddf96e9f194ea1416bceb5f1eafd263188dabdfe1f0d557bc542e439e0e1a"),
}


def raw(name):
    """Download once, check the sha256, return the local path."""
    url, sha = FILES[name]
    os.makedirs(CACHE, exist_ok=True)
    path = os.path.join(CACHE, name)
    if not os.path.exists(path):
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (research data)"})
        with urllib.request.urlopen(req, timeout=300) as r, open(path, "wb") as fh:
            fh.write(r.read())
    with open(path, "rb") as fh:
        assert hashlib.sha256(fh.read()).hexdigest() == sha, name + " changed at the source"
    return path


def write(table, wide, items, allowed, covs):
    """Melt `items` ({source column: item code}) and write one IRW table."""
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
    long = long[["id", "item", "resp"] + covs].sort_values(["id", "item"])
    assert not long.duplicated(["id", "item"] + (["wave"] if "wave" in covs else [])).any()
    assert long["id"].nunique() >= 100 and long["item"].nunique() == len(items)
    fails = [c for c in run_qc(long, permitted_values=allowed) if c.status == "fail"]
    assert not fails, fails
    os.makedirs(OUT, exist_ok=True)
    long.to_csv(os.path.join(OUT, table + ".csv"), index=False)
    print(f"{table}: {long['id'].nunique()} ids, {long['item'].nunique()} items, {len(long)} rows")


def main():
    d = list(pyreadr.read_r(raw("merged_data_all.rds")).values())[0]
    assert d.shape == (546, 1597), d.shape
    d["id"] = range(1, len(d) + 1)                                    # not the survey platform id
    d["cov_age"] = pd.to_numeric(d["age_T1"], errors="coerce")
    d["cov_gender"] = d["gender_T1"].astype(object).str.lower()
    keep = ["id", "cov_age", "cov_gender"]
    for table, prefixes in [
        ("home_attitudes", ["attitudes"]), ("owning_importance", ["own_importance"]), ("renting_importance", ["renting_importance"]),
        ("perceived_control", ["pbc"]), ("home_norms", ["family_norm", "peer_norm", "society_norm"]), ("home_intention", ["intention"]),
        ("consumption_attitude", ["consumption_attitude"]), ("investment_attitude", ["investment_attitude"]),
    ]:
        waves = []
        for t in (1, 2, 3):
            cols = {c: re.sub(r"^(family|peer|society)_norm", r"norm_\1", c[:-3]) for c in d.columns if re.fullmatch("(" + "|".join(prefixes) + rf")_\d+_T{t}", c)}
            if cols:
                waves.append(d[keep + list(cols)].rename(columns=cols).assign(wave=t))
        both = pd.concat(waves, ignore_index=True)
        items = {c: c for c in both.columns if c not in keep + ["wave"]}
        write("beckwith_2026_" + table, both, items, [1, 2, 3, 4, 5], ["wave"] + keep[1:])


if __name__ == "__main__":
    main()
