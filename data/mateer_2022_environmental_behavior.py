#!/usr/bin/env python3
# Source: https://journals.plos.org/plosone/article?id=10.1371/journal.pone.0274083
# DOI: 10.1371/journal.pone.0274083
# Paper: Mateer, Melton, Miller, Lawhon, Agans & Taff (2022), PLOS ONE 17(10), e0274083.
# Data: S1_Data.csv
# License: CC0 1.0 (stated on the article page)
# Codebook: none
# Pro-environmental behaviour, seven options from "Never" to "As frequently as possible" (0-6), 18
# items (private and public behaviours and the candidates dropped from the final scale), and
# environmental identity (14 items, 0-6). 1,043 US residents matched to census quotas and 1,978
# people on the Leave No Trace mailing list; respondents who answered no item drop out.
# Not built: ECOVAL, ANTVAL, Spec_* and LNT_GBB (-3 to 3), which the article does not define well
# enough to name. Ethnicity and nationality are not carried.
# Item text: shipped for the behaviour items (article's Table 1 and S1 Appendix); not for environmental identity
# PII: a Zip_Code column (a geographic code) is dropped; no other identifiers.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "mateer_2022_environmental_behavior")
FILES = {
    "S1_Data.csv": ("https://journals.plos.org/plosone/article/file?type=supplementary&id=10.1371/journal.pone.0274083.s001",
        "0b5e953c9e57efe8f53e493c3906a786214ae93aa01abe87c487d18f3c1fc7bc"),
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
    d = pd.read_csv(raw("S1_Data.csv"), encoding_errors="replace")
    assert d.shape == (3021, 88), d.shape
    d["id"] = range(1, len(d) + 1)
    d["cov_sample"] = d["Sample_POP"].map({"LNT": "Leave No Trace members", "GEN": "US general population"})
    age = pd.to_numeric(d["Age"], errors="coerce")
    d["cov_age"] = age.where(age >= 10)                               # the file has ages such as 1
    covs = ["cov_sample", "cov_age"]
    for src, cov in [("Gender", "cov_gender"), ("Education", "cov_education"), ("Income", "cov_income")]:
        s = d[src].astype(str).str.strip()
        d[cov] = s.where(~s.isin(["", "nan"]))
        covs.append(cov)
    peb = ["Recycle", "Reuse_Bags", "Vol_NatAreas", "Comm_CleanUp"]
    peb += [c for c in d.columns if re.match(r"(Priv|Pub)_PEB_\d+$", c)]
    eid = [c for c in d.columns if re.match(r"EID_\d+$", c)]
    assert len(peb) == 18 and len(eid) == 14
    write("mateer_2022_peb", d, {c: c for c in peb}, list(range(7)), covs)
    write("mateer_2022_environmental_identity", d, {c: c for c in eid}, list(range(7)), covs)


if __name__ == "__main__":
    main()
