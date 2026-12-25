#!/usr/bin/env python3
# Source: https://europepmc.org/article/PMC/PMC8627126
# DOI: 10.7717/peerj.12531
# Paper: Kazemitabar & Garcia (2021), PeerJ 9, e12531.
# Data: peerj-09-12531-s001.sav
# License: CC BY 4.0 (stated in the article; the data file is its own supplemental file)
# Codebook: none
# Iranian university students who smoke, 392 people. Questionnaire on Smoking Urges (12 items,
# 1-7) and Nicotine Dependence Syndrome Scale (19 items, 1-5).
# Direction: QSU items 3, 5, 6 and 8 are already reverse-scored. The article marks those four as
# reversed, and every QSU item correlates positively with the others.
# The 12 motivation-for-cessation columns are not built: they are almost uncorrelated with one
# another, although the article names two six-item factors.
# Item text: not shipped -- the article's appendix prints the English and Persian QSU items; rights to the wording were not checked.
# PII: no names, contact details, dates or locations in the file.
# id is the row position in the source file; resp is as recorded unless stated above.

import hashlib
import io
import os
import re
import sys
import urllib.request
import zipfile

import pandas as pd
import pyreadstat

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from irw_validate._checks import run_qc  # noqa: E402

OUT = os.path.join(ROOT, "automated_finding", "irw_output")
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "kazemitabar_2021_smoking_urges")
FILES = {
    "peerj-09-12531-s001.sav": ("https://www.ebi.ac.uk/europepmc/webservices/rest/PMC8627126/supplementaryFiles?includeInlineImage=false",
        "9a1d0eb66495e60eeffe66fac98fa8d0045fa6a6bea9bc9f44cf8a6d7b9b9294"),
}


def raw(name):
    """Download once, check the sha256, return the local path."""
    url, sha = FILES[name]
    os.makedirs(CACHE, exist_ok=True)
    path = os.path.join(CACHE, name)
    if not os.path.exists(path):
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (research data)"})
        with urllib.request.urlopen(req, timeout=300) as r:
            data = zipfile.ZipFile(io.BytesIO(r.read())).read(name)   # one file of the article's archive
        with open(path, "wb") as fh:
            fh.write(data)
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
    d, _ = pyreadstat.read_sav(raw("peerj-09-12531-s001.sav"))
    assert d.shape == (392, 55), d.shape
    d["id"] = range(1, len(d) + 1)
    d["cov_age"] = d["Age"]
    d["cov_gender"] = d["Gender"].map({1: "female", 2: "male"})
    covs = ["cov_age", "cov_gender"]
    ndss = {c: c for c in d.columns if re.fullmatch(r"NDSS\d+[A-Z]", c)}
    assert len(ndss) == 19
    write("kazemitabar_2021_smoking_urges", d, {f"QSU{i}": f"QSU{i}" for i in range(1, 13)}, [1, 2, 3, 4, 5, 6, 7], covs)
    write("kazemitabar_2021_nicotine_dependence", d, ndss, [1, 2, 3, 4, 5], covs)


if __name__ == "__main__":
    main()
