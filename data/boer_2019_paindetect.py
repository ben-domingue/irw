#!/usr/bin/env python3
# Source: https://journals.plos.org/plosone/article?id=10.1371/journal.pone.0211880
# DOI: 10.1371/journal.pone.0211880
# Paper: de Boer et al. (2019), PLOS ONE 14(2), e0211880.
# Data: journal.pone.0211880.s005.sav
# License: CC BY 4.0 (stated on the article page; the data file is the article's own supporting information)
# Codebook: none
# Dutch patients with subacromial pain, 107 people, some of whom answered again (wave 2). The
# seven pain-quality items of the modified painDETECT (0 "never" to 5 "very strongly") and the
# DASH (30 items, 1 to 5).
# A DASH answer of 0 is not on the 1-5 scale and is dropped.
# S-LANSS is not built: the file holds the weighted points, not the answers. The DASH work and
# sport modules are not carried.
# Item text: not shipped -- the variable labels are short English descriptions, not the Dutch items people read.
# PII: no names, contact details, dates or locations in the file.
# id is the row position in the source file; resp is as recorded unless stated above.

import hashlib
import os
import re
import sys
import urllib.request

import pandas as pd
import pyreadstat

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from irw_validate._checks import run_qc  # noqa: E402

OUT = os.path.join(ROOT, "automated_finding", "irw_output")
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "boer_2019_paindetect")
FILES = {
    "journal.pone.0211880.s005.sav": ("https://journals.plos.org/plosone/article/file?type=supplementary&id=10.1371/journal.pone.0211880.s005",
        "92c2df2dc28525aa2ea08d2a92ee312e724647f836758b09e3620367fe5c8448"),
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
    d = pyreadstat.read_sav(raw("journal.pone.0211880.s005.sav"))[0]
    assert d.shape == (107, 141), d.shape
    d["id"] = range(1, len(d) + 1)
    d["cov_age"] = d["age"]
    d["cov_gender"] = d["gender"].map({1: "male", 2: "female"})
    pain = ["burning", "tingling", "lighttouch", "shooting", "coldwarm", "numbness", "lightpressure"]
    first = {**{"mPDQ" + p: "mPDQ" + p for p in pain}, **{f"DASH_{i}": f"DASH_{i}" for i in range(1, 31)}}
    again = {"mPDQrepeat_" + p: "mPDQ" + p for p in pain}
    for c in d.columns:                                               # DASHrepeat_1, also spelt DAShrepeat_ and DASHrepeap_
        m = re.fullmatch(r"(?i)dashrepea[tp]_(\d+)", c)
        if m:
            again[c] = "DASH_" + m[1]
    assert sorted(again.values()) == sorted(first.values())
    keep = ["id", "cov_age", "cov_gender"]
    w1 = d[keep + list(first)].assign(wave=1)
    w2 = d[keep + list(again)].rename(columns=again).assign(wave=2)
    both = pd.concat([w1, w2], ignore_index=True)
    covs = ["wave", "cov_age", "cov_gender"]
    write("boer_2019_paindetect", both, {"mPDQ" + p: "mPDQ" + p for p in pain}, [0, 1, 2, 3, 4, 5], covs)
    write("boer_2019_dash", both, {f"DASH_{i}": f"DASH_{i}" for i in range(1, 31)}, [1, 2, 3, 4, 5], covs)


if __name__ == "__main__":
    main()
