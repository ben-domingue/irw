#!/usr/bin/env python3
# Source: https://doi.org/10.7717/peerj.20725
# DOI: 10.7717/peerj.20725
# Vicentin, S., Chiriatti, L., & Cona, G. (2026). The structure of personality in Parkinson's disease and the effects of age, years since diagnosis, and impulsivity [Data set]. PeerJ. https://doi.org/10.7717/peerj.20725
# Data: data.xlsx
# License: CC BY 4.0 (stated on the deposit)
# Codebook: none; the headings name scale and item
# 239 people with Parkinson's disease in Italy. HEXACO: answers as given; names ending in _r mark the items to be reversed for scoring and are kept without the ending. One answer of 0 is outside 1-7 and dropped. The attention check is not used. Impulse control: the behaviour and the question number of the scale.
# Item text: not shipped -- HEXACO-60 and QUIP-RS, no grant; the file has item names only
# PII: none in the file.
# id is the row position in the source file unless stated above; resp is as recorded unless stated above.

import hashlib
import io
import os
import re
import sys
import urllib.request
import zipfile

import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from irw_validate._checks import run_qc  # noqa: E402

OUT = os.path.join(ROOT, "automated_finding", "irw_output")
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "vicentin_2026_parkinson_personality")
FILES = {
    'data.xlsx': ('https://www.ebi.ac.uk/europepmc/webservices/rest/PMC12925408/supplementaryFiles#peerj-14-20725-s001.xlsx',
        '08bcf6384584374b8edf275c9e751eb21e8d0caf46d1dd34d17e88504f496a80'),
}


def raw(name):
    """Download once, check the sha256, return the local path."""
    url, sha = FILES[name]
    os.makedirs(CACHE, exist_ok=True)
    path = os.path.join(CACHE, name)
    if not os.path.exists(path):
        url, member = url.split("#")
        req = urllib.request.Request(url, headers={"User-Agent": "irw-pipeline/1.0"})
        with urllib.request.urlopen(req, timeout=1200) as r:
            body = zipfile.ZipFile(io.BytesIO(r.read())).read(member)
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
    d = pd.read_excel(raw("data.xlsx"))
    assert len(d) == 239
    d["id"] = range(1, 240)
    d["cov_gender"] = d["Gender"].map({"F": "female", "M": "male"})
    d["cov_age"] = d["PD_Age"].where(d["PD_Age"] > 17).astype("Int64")
    d["cov_years_since_diagnosis"] = d["Year_since_Dx"]
    covs = ["cov_gender", "cov_age", "cov_years_since_diagnosis"]
    hexaco = {c: re.sub("_r$", "", c) for c in d.columns if re.match(r"HE_[HEXACO]_", c)}
    assert len(hexaco) == 60
    write("vicentin_2026_hexaco60", d, hexaco, [1, 2, 3, 4, 5, 6, 7], covs)
    write("vicentin_2026_impulse_control", d, [f"{b}_{i}" for i in (1, 2, 3, 4) for b in ("Gambling", "Sex", "Shopping", "Eating", "Hobby", "Punding", "Pharmacs")], [0, 1, 2, 3, 4], covs)


if __name__ == "__main__":
    main()
