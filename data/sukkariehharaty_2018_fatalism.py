#!/usr/bin/env python3
# Source: https://journals.plos.org/plosone/article?id=10.1371/journal.pone.0190719
# DOI: 10.1371/journal.pone.0190719
# Paper: Sukkarieh-Haraty et al. (2018), PLOS ONE 13(1), e0190719.
# Data: journal.pone.0190719.s001.xls
# License: CC BY 4.0 (stated on the article page; the data file is the article's own supporting information)
# Codebook: none
# Adults with type 2 diabetes in Lebanon. 12-item Diabetes Fatalism Scale, Arabic version, 1
# "strongly disagree" to 6 "strongly agree".
# Participants 166 to 172, seven consecutive rows, hold 0 and 7 throughout, values the 1-6 scale
# does not have; those rows are left out. One more 0 elsewhere is dropped.
# Six participant numbers (232-236, 238) appear twice with different ages, sexes and answers; they
# are treated as different people.
# Item text: not shipped -- the file carries item numbers only.
# PII: no names, contact details, dates or locations in the file.
# id is the row position in the source file; resp is as recorded unless stated above.

import hashlib
import os
import sys
import urllib.request

import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from irw_validate._checks import run_qc  # noqa: E402

OUT = os.path.join(ROOT, "automated_finding", "irw_output")
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "sukkariehharaty_2018_fatalism")
FILES = {
    "journal.pone.0190719.s001.xls": ("https://journals.plos.org/plosone/article/file?type=supplementary&id=10.1371/journal.pone.0190719.s001",
        "855b54203a2cf402d8a1d19a67a02994199e8695e6fe0fce423491c6ce73eebc"),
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
    d = pd.read_excel(raw("journal.pone.0190719.s001.xls"))
    assert len(d) == 280, d.shape
    d["id"] = range(1, len(d) + 1)                                    # six participant numbers are used for two people
    block = d["Participant ID"].between(166, 172)
    assert block.sum() == 7
    d = d[~block].copy()
    d["cov_age"] = d["Age"]
    d["cov_gender"] = d["Sex (1M, 2F)"].map({1: "male", 2: "female"})
    write("sukkariehharaty_2018_fatalism", d, {f"Fatalism{i}": f"Fatalism{i}" for i in range(1, 13)}, [1, 2, 3, 4, 5, 6], ["cov_age", "cov_gender"])


if __name__ == "__main__":
    main()
