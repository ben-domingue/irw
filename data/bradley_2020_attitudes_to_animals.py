#!/usr/bin/env python3
# Source: https://journals.plos.org/plosone/article?id=10.1371/journal.pone.0227948
# DOI: 10.1371/journal.pone.0227948
# Paper: Bradley, Mennie, Bibby & Cassaday (2020), PLOS ONE 15(1), e0227948.
# Data: S2_Data.csv
# License: CC BY 4.0 (stated on the article page; the data file is the article's own supporting information)
# Codebook: none
# Survey 2 of the article. Animal Attitude Scale short form (10 items), Animal Purpose
# Questionnaire (five purposes by twelve species) and Belief in Animal Mind (four questions by
# twelve species, 1-7).
# Direction: the article scores 5 as "strongly agree", but the file runs the other way, 1 =
# strongly agree to 5 = strongly disagree. "It is morally wrong to hunt wild animals just for
# sport" averages 1.3, and use of dogs and dolphins averages above 4. Values are as deposited; the
# direction is read from these means, not from a codebook.
# Survey 1 (128 people) is not built: its item columns hold filled-in means. The AES block has
# undocumented codes. Country, ethnicity and religion columns are free text or have no key and are
# not carried.
# Item text: not shipped -- the ten Animal Attitude Scale statements are column headers in the source; rights were not checked.
# PII: none found (all columns read; no names, emails, dates of birth or free-text identifiers).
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "bradley_2020_attitudes_to_animals")
FILES = {
    "S2_Data.csv": ("https://journals.plos.org/plosone/article/file?type=supplementary&id=10.1371/journal.pone.0227948.s004",
        "29cdbc53d429e866878d62dbc0d2ee75d08b8b4addca988a85295599dc460835"),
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
    d = pd.read_csv(raw("S2_Data.csv"), encoding_errors="replace")
    assert d.shape == (625, 152), d.shape
    d["id"] = range(1, len(d) + 1)
    age = pd.to_numeric(d["Q8.3.Age"], errors="coerce")
    d["cov_age"] = age.where(age.between(10, 100))
    d["cov_gender"] = d["Q8.2.Gender"].map({1: "male", 2: "female", 3: "other", 4: "prefer not to say"})
    covs = ["cov_age", "cov_gender"]
    aas = {c: re.match(r"HQ2\.\d+", c).group(0) for c in d.columns if c.startswith("HQ2.")}      # header = code + statement
    apq = {c: c for c in d.columns if c.startswith("APQ_")}
    bam = {c: c for c in d.columns if c.startswith("BAMQ")}
    assert (len(aas), len(apq), len(bam)) == (10, 60, 48)
    write("bradley_2020_animal_attitude", d, aas, [1, 2, 3, 4, 5], covs)
    write("bradley_2020_animal_purpose", d, apq, [1, 2, 3, 4, 5], covs)
    write("bradley_2020_animal_mind", d, bam, list(range(1, 8)), covs)


if __name__ == "__main__":
    main()
