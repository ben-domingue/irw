#!/usr/bin/env python3
# Source: https://osf.io/4fhqx/
# DOI: 
# Bacaro, V., Crocetti, E., & De Lise, F. (2025). Night owls and early birds: The role of adolescents’ chronotype on educational identity trajectories [Data set]. OSF. https://osf.io/4fhqx/
# Data: Dataset_OSF.csv
# License: CC BY 4.0 (stated on the deposit)
# Codebook: https://osf.io/download/9dtrz/
# Italian adolescents in secondary school, 1,134 people. No DOI on the deposit.
# rmeq: reduced Morningness-Eveningness Questionnaire for children and adolescents, wave 1, 5 items, scored points (items 1 and 3-4 run 1-5, item 2 1-4, item 5 0, 2, 4 or 6).
# educational_identity: U-MICS, education, 13 items, 1-5, four waves (a, b, c, d in the file). 9999 is missing.
# Item text: not shipped -- the English wording is in Readme.pdf, but both are published scales with no terms found.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "bacaro_2025_chronotype_identity")
FILES = {
    'Dataset_OSF.csv': ('https://osf.io/download/9n6wh/',
        '94d5eac75187b17c6092369bfdd9f203a1f81e347493cb2ea909684d00553221'),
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
    d = pd.read_csv(raw("Dataset_OSF.csv"), sep=";", decimal=",", encoding="utf-8-sig")
    assert len(d) == 1134
    d["id"] = range(1, 1135)
    d["cov_gender"] = d["Asex"].map({0: "male", 1: "female"})
    d["cov_age"] = pd.to_numeric(d["Aage"], errors="coerce").where(lambda s: s < 100).round(2)
    d["cov_track"] = d["Atrack"].map({0: "lyceum", 1: "technical school", 2: "professional school"})
    covs = ["cov_gender", "cov_age", "cov_track"]
    write("bacaro_2025_rmeq", d, {f"aAme{i}": f"Ame{i}" for i in range(1, 6)}, [0, 1, 2, 3, 4, 5, 6], covs)
    long = []
    for w, p in enumerate("abcd", 1):
        x = d[["id"] + covs + [f"{p}Aue{i}" for i in range(1, 14)]].rename(columns={f"{p}Aue{i}": f"Aue{i}" for i in range(1, 14)})
        x["wave"] = w
        long.append(x)
    write("bacaro_2025_educational_identity", pd.concat(long, ignore_index=True), [f"Aue{i}" for i in range(1, 14)], [1, 2, 3, 4, 5], ["wave"] + covs)


if __name__ == "__main__":
    main()
