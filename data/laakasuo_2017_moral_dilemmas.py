#!/usr/bin/env python3
# Source: https://doi.org/10.6084/m9.figshare.4545952.v1
# DOI: 10.1038/srep45526
# Paper: Laakasuo, Sundvall & Drosinou (2017), Scientific Reports 7, 45526.
# Data: TDDSmoraldilemmasTotal.csv
# License: CC BY 4.0 (DataCite record of the figshare DOI)
# Codebook: none
# Six samples (cov_study, 1,394 people). Three Domain Disgust Scale (21 items), ratings of twelve
# moral dilemmas (1-7) and, in four of the samples, the 16-item Social Dominance Orientation scale
# (1-7).
# The disgust items are coded 0-6 in samples 1, 4, 5 and 6 and 1-7 in samples 2 and 3; samples 2
# and 3 are shifted down by one here so that all run 0-6.
# sdo9 to sdo16 run opposite to sdo1 to sdo8 and are as answered. The second question of each
# dilemma (dv1_*_Q_2) is on different scales across samples and is not built. Gender has no key
# and language is recorded inconsistently; neither is carried.
# Item text: not shipped -- the deposit has item numbers only.
# PII: no names, contact details, dates or locations in the file.
# id is the row position in the source file; resp is as recorded unless stated above.

import hashlib
import os
import re
import sys
import urllib.request

import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from irw_validate._checks import run_qc  # noqa: E402

OUT = os.path.join(ROOT, "automated_finding", "irw_output")
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "laakasuo_2017_moral_dilemmas")
FILES = {
    "TDDSmoraldilemmasTotal.csv": ("https://ndownloader.figshare.com/files/7363147",
        "5ccb5c5111c86ff38ee5adcbc56f03afb08304494626276dbd084cec864aae1e"),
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
    d = pd.read_csv(raw("TDDSmoraldilemmasTotal.csv"))
    assert d.shape == (1394, 66), d.shape
    d["id"] = range(1, len(d) + 1)                                    # ppt is filled for one sample only
    d["cov_study"] = d["DataSetNumber"].astype(int)
    d["cov_age"] = pd.to_numeric(d["age"], errors="coerce").astype("Int64")
    covs = ["cov_study", "cov_age"]
    tdds = [f"tdds{i}" for i in range(1, 22)]
    d[tdds] = d[tdds].apply(pd.to_numeric, errors="coerce")
    late = d["cov_study"].isin([2, 3])                                # these two samples were coded 1-7, the others 0-6
    assert d.loc[late, tdds].min().min() == 1 and d.loc[~late, tdds].max().max() == 6
    d.loc[late, tdds] = d.loc[late, tdds] - 1
    write("laakasuo_2017_tdds", d, {c: c for c in tdds}, list(range(7)), covs)
    dil = [c for c in d.columns if re.fullmatch(r"[A-Z]\w+_1", c)]
    assert len(dil) == 12
    write("laakasuo_2017_moral_dilemmas", d, {c: c[:-2] for c in dil}, list(range(1, 8)), covs)
    write("laakasuo_2017_sdo16", d, {f"sdo{i}": f"sdo{i}" for i in range(1, 17)}, list(range(1, 8)), covs)


if __name__ == "__main__":
    main()
