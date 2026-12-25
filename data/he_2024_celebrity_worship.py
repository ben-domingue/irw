#!/usr/bin/env python3
# Source: https://journals.plos.org/plosone/article?id=10.1371/journal.pone.0303683
# DOI: 10.1371/journal.pone.0303683
# Paper: He & Liu (2024), PLOS ONE 19(5), e0303683.
# Data: S2_Dataset.xlsx
# License: CC BY 4.0 (stated on the article page; the data file is the article's own supporting information)
# Codebook: none
# Chinese Excessive Celebrity Worship Behavior Questionnaire, 36 items in nine factors, 1 (very
# inconsistent) to 5 (very consistent), and the 27-item idol worship questionnaire used as its
# criterion (blocks J to N). 804 fans, the paper's sample 2.
# Sample 1 (S1 Dataset, 465 people) is not built: 71 of its 36-item answer rows also appear in
# sample 2, so the two files overlap.
# The columns f1-f9 and *ave are subscale means and are not carried; time spent and frequency are
# coded without a key.
# Item text: shipped for the 36-item scale (English items of the article's Table 2); not for the idol worship questionnaire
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "he_2024_celebrity_worship")
FILES = {
    "S2_Dataset.xlsx": ("https://journals.plos.org/plosone/article/file?type=supplementary&id=10.1371/journal.pone.0303683.s002",
        "247af021005821b38efab773588d7e8842bd72a78800f08668caae15fee15404"),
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
    d = pd.read_excel(raw("S2_Dataset.xlsx"))
    assert d.shape == (804, 81), d.shape
    d["id"] = range(1, len(d) + 1)
    assert d["gender"].value_counts().to_dict() == {2: 621, 1: 183}    # 183 men, 621 women in the paper
    d["cov_gender"] = d["gender"].map({1: "male", 2: "female"})
    ages = {2: "20 and below", 3: "20 and below", 4: "21-23", 5: "24-26", 6: "27-30", 7: "over 30", 8: "over 30", 9: "over 30"}
    d["cov_age_group"] = d["age"].map(ages)
    assert d["cov_age_group"].value_counts().to_dict() == {"27-30": 274, "24-26": 230, "21-23": 132, "over 30": 96, "20 and below": 72}
    main_items = [c for c in d.columns if re.match(r"[abceghirw]\d$", c)]
    idol = [c for c in d.columns if re.match(r"[Jklmn]\d$", c)]
    assert len(main_items) == 36 and len(idol) == 27
    write("he_2024_excessive_celebrity_worship", d, {c: c for c in main_items}, [1, 2, 3, 4, 5], ["cov_gender", "cov_age_group"])
    write("he_2024_idol_worship", d, {c: c for c in idol}, [1, 2, 3, 4, 5], ["cov_gender", "cov_age_group"])


if __name__ == "__main__":
    main()
