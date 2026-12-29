#!/usr/bin/env python3
# Source: https://journals.plos.org/plosone/article?id=10.1371/journal.pone.0250922
# DOI: 10.1371/journal.pone.0250922
# Paper: Malinakova, Korinek, Tavel, Polackova Solcova, Koenig, van Dijk & Reijneveld (2021), PLOS ONE 16(5), e0250922.
# Data: S5_File.sav
# License: CC BY 4.0 (stated on the article page; the data file is the article's own supporting information)
# Codebook: none
# Czech adults, online survey (522 people; each scale was given to part of the sample). Brief
# Symptom Inventory (53 items, 0-4), Daily Spiritual Experience Scale (15 items, 1-6) and a
# 13-item social desirability scale (0/1).
# DSES16 is left out: it was asked on 1-4 and deposited rescaled. The picture-based emotion
# choices, which are categories without an order, and the cortisol data are not built.
# Item text: not shipped -- the deposit has item numbers only.
# PII: none found (all columns read; no names, emails, dates of birth or free-text identifiers).
# id is the row position in the source file; resp is as recorded unless stated above.

import hashlib
import os
import sys
import urllib.request

import pandas as pd
import pyreadstat

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from irw_validate._checks import run_qc  # noqa: E402

OUT = os.path.join(ROOT, "automated_finding", "irw_output")
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "malinakova_2021_bsi_dses")
FILES = {
    "S5_File.sav": ("https://journals.plos.org/plosone/article/file?type=supplementary&id=10.1371/journal.pone.0250922.s005",
        "7277b59bfe10a8b1179f4ad0fc824ade689f5bc714dd3a9a5e5bf427c8fa7149"),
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
    assert not long.duplicated(["id", "item"]).any()
    assert long["id"].nunique() >= 100 and long["item"].nunique() == len(items)
    fails = [c for c in run_qc(long, permitted_values=allowed) if c.status == "fail"]
    assert not fails, fails
    os.makedirs(OUT, exist_ok=True)
    long.to_csv(os.path.join(OUT, table + ".csv"), index=False)
    print(f"{table}: {long['id'].nunique()} ids, {long['item'].nunique()} items, {len(long)} rows")


def main():
    d, m = pyreadstat.read_sav(raw("S5_File.sav"))
    assert d.shape == (522, 331), d.shape
    d["id"] = range(1, len(d) + 1)
    d["cov_gender"] = d["sex"].map(m.variable_value_labels["sex"])
    d["cov_age"] = d["age"].where(d["age"] <= 100)                    # one recorded age of 117
    covs = ["cov_age", "cov_gender"]
    write("malinakova_2021_bsi53", d, {f"BSI_53_{i}": f"BSI_53_{i}" for i in range(1, 54)}, [0, 1, 2, 3, 4], covs)
    write("malinakova_2021_dses", d, {f"DSES{i}": f"DSES{i}" for i in range(1, 16)}, [1, 2, 3, 4, 5, 6], covs)
    write("malinakova_2021_social_desirability", d, {f"SocDes{i}": f"SocDes{i}" for i in range(1, 14)}, [0, 1], covs)


if __name__ == "__main__":
    main()
