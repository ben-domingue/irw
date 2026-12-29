#!/usr/bin/env python3
# Source: https://zenodo.org/records/11528510
# DOI: 10.5281/zenodo.11528510
# Caetano Santos, A., Arriaga, P., & Simões, C. (2024). Catching the audience in a job interview: Effects of emotion regulation strategies on subjective, physiological, and behavioural responses [Data set]. Zenodo. https://doi.org/10.5281/zenodo.11528510
# Data: Database_CatchingTheAudience2021.sav
# License: CC BY 4.0 (stated on the deposit)
# Codebook: https://zenodo.org/api/records/11528510/files/Codebook_CatchingTheAudience.pdf/content
# 100 people assigned at random to suppress or to reappraise their emotions in a stressful mock job interview. Waves: at rest (1) and at the interview (2).
# The answers are as given; the anxiety items worded for calm are not reversed (the file's _r copies are not used).
# Heart rate measures, ratings of the task and the free text on illness and medicine are not used.
# Item text: not shipped -- the codebook has the wording; the scales are published instruments (LSAS, STAI, PANAS) with no grant found.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "caetanosantos_2024_interview")
FILES = {
    'Database_CatchingTheAudience2021.sav': ('https://zenodo.org/api/records/11528510/files/Database_CatchingTheAudience2021.sav/content',
        'a0f00762465a36ba76a4dcf3e893e1abce856411ed827a64e3df8726bfc277c7'),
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
    d = pd.read_spss(raw('Database_CatchingTheAudience2021.sav'), convert_categoricals=False)
    assert len(d) == 100
    d["id"] = range(1, 101)
    d["cov_age"] = d["Age"]
    d["cov_condition"] = d["Group"].map({1: "expressive suppression", 2: "combined cognitive reappraisal"})
    covs = ["cov_age", "cov_condition"]
    write("caetanosantos_2024_interview_lsas", d, [f"LSAS{i}_Anxiety" for i in range(1, 25)], [1, 2, 3, 4], covs)
    parts = []
    for w in (1, 2):
        e = d[["id"] + covs].copy()
        e["wave"] = w
        for p, n in (("STAI", 20), ("Shame", 5), ("PANASP", 5)):
            for i in range(1, n + 1):
                e[f"{p}{i}"] = d[f"M{w}_{p}{i}"]
        parts.append(e)
    long = pd.concat(parts, ignore_index=True)
    covs = ["wave"] + covs
    write("caetanosantos_2024_interview_stai", long, [f"STAI{i}" for i in range(1, 21)], [1, 2, 3, 4], covs)
    write("caetanosantos_2024_interview_shame", long, [f"Shame{i}" for i in range(1, 6)], [1, 2, 3, 4, 5], covs)
    write("caetanosantos_2024_interview_affect", long, [f"PANASP{i}" for i in range(1, 6)], [1, 2, 3, 4, 5], covs)


if __name__ == "__main__":
    main()
