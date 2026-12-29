#!/usr/bin/env python3
# Source: https://zenodo.org/records/4058389
# DOI: 10.5281/zenodo.4058389
# Unterfrauner, E. (2020). Self-efficacy questionnaire for children - Results [Data set]. Zenodo. https://doi.org/10.5281/zenodo.4058389
# Data: data.csv
# License: CC BY 4.0 (stated on the deposit)
# Codebook: DOIT D6.9 evaluation report (names the test)
# 632 children aged 6 to 16 in maker workshops in ten European countries, each with a drawing test before (wave 0) and after (wave 1). Despite the name of the file, its item columns are the 14 criteria scored on the Test for Creative Thinking - Drawing Production (TSD-Z, Urban & Jellen), not the 16 self-efficacy questions, which are not in the file. The columns keep the German short names of the criteria (Wf, Eg, Ne ...). Zf, the time criterion, is blank for many. One row is an exact copy of another and is left out. id is the row, because about 20 codes are used for two different children.
# Item text: not shipped -- the file has short names only, for a published test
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "unterfrauner_2020_drawing_creativity")
FILES = {
    'data.csv': ('https://zenodo.org/api/records/4058389/files/Self-efficacy%20results.csv/content',
        'bfce7f59fc1bd0fa628b1a94070f6b0d2152a9244e7ea85dcb1ee98074af35e4'),
}


def raw(name):
    """Download once, check the sha256, return the local path."""
    url, sha = FILES[name]
    os.makedirs(CACHE, exist_ok=True)
    path = os.path.join(CACHE, name)
    if not os.path.exists(path):
        req = urllib.request.Request(url, headers={"User-Agent": "irw-pipeline/1.0"})
        with urllib.request.urlopen(req, timeout=1200) as r:
            body = r.read()
        assert hashlib.sha256(body).hexdigest() == sha, name + " changed at the source"
        with open(path, "wb") as fh:
            fh.write(body)
    with open(path, "rb") as fh:
        assert hashlib.sha256(fh.read()).hexdigest() == sha, name + " changed at the source"
    return path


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
    d = pd.read_csv(raw("data.csv"), sep=None, engine="python", encoding="utf-8-sig", dtype=str)
    assert len(d) == 633
    d = d[~d.duplicated([c for c in d.columns if "Sum" not in c])].reset_index(drop=True)
    assert len(d) == 632
    d["id"] = range(1, 633)
    d["cov_age"] = pd.to_numeric(d["Age"], errors="coerce")
    d["cov_gender"] = d["Gender"].str.strip().replace("", pd.NA)
    d["cov_country"] = d["Country"].where(d["Country"].str.len() > 2)
    crit = ["Wf", "Eg", "Ne", "Vz", "Vth", "Bfa", "Bfu", "Pe", "Hu", "Uka", "Ukb", "Ukc", "Ukd", "Zf"]
    parts = []
    for w, pre in enumerate(("Pre", "Post")):
        x = d[["id", "cov_age", "cov_gender", "cov_country"] + [pre + c for c in crit]].copy()
        x.columns = ["id", "cov_age", "cov_gender", "cov_country"] + crit
        x["wave"] = w
        parts.append(x)
    write("unterfrauner_2020_tct_dp", pd.concat(parts, ignore_index=True), crit, [0, 1, 2, 3, 4, 5, 6], ["wave", "cov_age", "cov_gender", "cov_country"])


if __name__ == "__main__":
    main()
