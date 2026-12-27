#!/usr/bin/env python3
# Source: https://doi.org/10.1371/journal.pone.0216419
# DOI: 10.1371/journal.pone.0216419
# Sturmbauer, S. C., Shields, G. S., Hetzel, E. L., Rohleder, N., & Slavich, G. M. (2019). The Stress and Adversity Inventory for Adults (Adult STRAIN) in German: An overview and initial validation. PLOS ONE, 14(5), e0216419. https://doi.org/10.1371/journal.pone.0216419
# Data: journal.pone.0216419.s001.csv
# License: CC BY 4.0 (stated in the article)
# Codebook: none
# 298 adults. The recoded copies (_r) and the totals are not used: answers are as given.
# Adverse Childhood Experiences and Life Events Checklist are yes (1) or no (0); PHQ-9: -77 is a missing answer; 0 on the 1-7 personality items is not an answer; both are dropped.
# The interview on life stress (STRAIN) is in the file as totals only.
# Item text: not shipped -- published questionnaires; the file has item codes only.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "sturmbauer_2019_strain")
FILES = {
    'journal.pone.0216419.s001.csv': ('https://journals.plos.org/plosone/article/file?type=supplementary&id=10.1371/journal.pone.0216419.s001',
        'aab6b7c920dbd2d5f7820ed84d2fea100aaf52b425542336a1d952c37d1092e2'),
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
    d = pd.read_csv(raw('journal.pone.0216419.s001.csv'), sep=';')
    assert len(d) == 298
    d.columns = [c.strip("\ufeff") for c in d.columns]
    d["id"] = range(1, 299)
    d["cov_age"] = d["age"]
    covs = ["cov_age"]
    N = "sturmbauer_2019_strain_"
    r = range
    write(N + "ace", d, {f"t0_ACE_{i}": f"ACE_{i}" for i in r(1, 11)}, [0, 1], covs)
    write(N + "adsl", d, {f"t0_ADSL_{i}": f"ADSL_{i}" for i in r(1, 21)}, [0, 1, 2, 3], covs)
    write(N + "ctq", d, {f"t0_CTQ_{i}": f"CTQ_{i}" for i in r(1, 29)}, [1, 2, 3, 4, 5], covs)
    write(N + "lec", d, {f"t0_LEC{i}_dic": f"LEC{i}" for i in r(1, 18)}, [0, 1], covs)
    write(N + "phq9", d, {f"t0_PHQ9_{i}": f"PHQ9_{i}" for i in r(1, 10)}, [0, 1, 2, 3], covs)
    write(N + "pss10", d, {f"t0_PSS_{i}": f"PSS_{i}" for i in r(1, 11)}, [1, 2, 3, 4, 5], covs)
    write(N + "stai_state", d, {f"t0_STAI_S_{i}": f"STAI_S_{i}" for i in r(1, 21)}, [1, 2, 3, 4], covs)
    write(N + "stai_trait", d, {f"t0_STAI_T_{i}": f"STAI_T_{i}" for i in r(1, 21)}, [1, 2, 3, 4], covs)
    write(N + "tics", d, {f"t0_TICS_{i}": f"TICS_{i}" for i in r(1, 58)}, [1, 2, 3, 4, 5], covs)
    write(N + "tipi", d, {f"t0_TIPI_{i}": f"TIPI_{i}" for i in r(1, 11)}, list(r(1, 8)), covs)


if __name__ == "__main__":
    main()
