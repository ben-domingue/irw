#!/usr/bin/env python3
# Source: https://europepmc.org/article/PMC/PMC8162233
# DOI: 10.7717/peerj.11034
# Paper: Escribano et al. (2021), PeerJ 9, e11034.
# Data: peerj-09-11034-s001.sav
# License: CC BY 4.0 (stated in the article; the data file is its own supplemental file)
# Codebook: none
# Spanish nursing students, 255 people. Attitudes towards Medical Communication Scale (12 items, 1
# "strongly disagree" to 5 "strongly agree") and, for 203 of them, a 12-item communication self-
# efficacy questionnaire (1 "very insecure" to 10 "very confident").
# Direction is as answered; the reversed copies in the file (i2n_attitude and so on) are not used.
# Item text: not shipped -- no variable labels for the items beyond their numbers; the Spanish wording is not in the file.
# PII: no names, contact details, dates or locations in the file.
# id is the row position in the source file; resp is as recorded unless stated above.

import hashlib
import io
import os
import sys
import urllib.request
import zipfile

import pandas as pd
import pyreadstat

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from irw_validate._checks import run_qc  # noqa: E402

OUT = os.path.join(ROOT, "automated_finding", "irw_output")
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "escribano_2021_communication")
FILES = {
    "peerj-09-11034-s001.sav": ("https://www.ebi.ac.uk/europepmc/webservices/rest/PMC8162233/supplementaryFiles?includeInlineImage=false",
        "a35d0570b6d1d8d5c43ce88109179f1cfdb0ee739d136d14b9bf252383630743"),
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
    d, _ = pyreadstat.read_sav(raw("peerj-09-11034-s001.sav"))
    assert d.shape == (255, 42), d.shape
    d["id"] = range(1, len(d) + 1)
    d["cov_age"] = d["Age"]
    d["cov_gender"] = d["Gender"].map({1: "female", 2: "male"})
    covs = ["cov_age", "cov_gender"]
    write("escribano_2021_communication", d, {f"i{i}_attitude": f"i{i}_attitude" for i in range(1, 13)}, [1, 2, 3, 4, 5], covs)
    write("escribano_2021_self_efficacy", d, {f"i{i}_self_efficacy": f"i{i}_self_efficacy" for i in range(1, 13)}, list(range(1, 11)), covs)


if __name__ == "__main__":
    main()
