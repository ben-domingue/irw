#!/usr/bin/env python3
# Source: https://journals.plos.org/plosone/article?id=10.1371/journal.pone.0196608
# DOI: 10.1371/journal.pone.0196608
# Paper: Chaba et al. (2018), PLOS ONE 13(5), e0196608.
# Data: journal.pone.0196608.s001.xlsx
# License: CC BY 4.0 (stated on the article page; the data file is the article's own supporting information)
# Codebook: none
# French-speaking male athletes, 114 people (the concurrent-validity sample). French Drive for
# Muscularity Scale (11 items, 1 "not at all" to 6 "absolutely") and Male Body Dissatisfaction
# Scale (25 items, 1-6). Direction is as recorded.
# The muscularity columns are headed 1 to 11 in the file; the code adds the DMS prefix.
# Item text: not shipped -- the file carries item numbers only.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "chaba_2018_muscularity")
FILES = {
    "journal.pone.0196608.s001.xlsx": ("https://journals.plos.org/plosone/article/file?type=supplementary&id=10.1371/journal.pone.0196608.s001",
        "49f7c9e69bbd2cac8e261a6a7bce3143a6bfdd5da603b7e925d04f754c497cc9"),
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
    d = pd.read_excel(raw("journal.pone.0196608.s001.xlsx"))
    assert d.shape == (114, 51), d.shape
    d["id"] = range(1, len(d) + 1)
    d["cov_age"] = d["Age"]
    body = {c: c for c in d.columns if re.fullmatch(r"MBDS(GLO|MSL)?\d+", str(c))}
    assert len(body) == 25
    write("chaba_2018_muscularity", d, {i: f"DMS{i}" for i in range(1, 12)}, [1, 2, 3, 4, 5, 6], ["cov_age"])
    write("chaba_2018_body_dissatisfaction", d, body, [1, 2, 3, 4, 5, 6], ["cov_age"])


if __name__ == "__main__":
    main()
