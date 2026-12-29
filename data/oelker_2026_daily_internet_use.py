#!/usr/bin/env python3
# Source: https://journals.plos.org/plosone/article?id=10.1371/journal.pone.0352776
# DOI: 10.1371/journal.pone.0352776
# Paper: Oelker et al. (2026), PLOS ONE 21(7), e0352776.
# Data: journal.pone.0352776.s011.sav
# License: CC BY 4.0 (stated on the article page; the data file is the article's own supporting information)
# Codebook: none
# German internet users, 900 people asked every evening for 14 days (wave is the day). Six single
# questions on a 0-9 scale: mood, stress and temptation to use the activity every day, and
# pleasure, relief and neglect of other things only on days the person used it.
# cov_activity is the online activity each person was asked about, as coded in the file. The items
# measure different things and are kept together because they form one daily questionnaire.
# Item text: not shipped -- the variable labels are short English descriptions, not the German questions.
# PII: no names, contact details, dates or locations in the file.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "oelker_2026_daily_internet_use")
FILES = {
    "journal.pone.0352776.s011.sav": ("https://journals.plos.org/plosone/article/file?type=supplementary&id=10.1371/journal.pone.0352776.s011",
        "acf0ca91cead61fee924b3a9c11f19fa627d83d82cae682fd020a37ba1fdbee3"),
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
    d = pyreadstat.read_sav(raw("journal.pone.0352776.s011.sav"))[0]
    assert d.shape == (900, 151), d.shape
    d["id"] = range(1, len(d) + 1)
    d["cov_age"] = d["Age"]
    d["cov_gender"] = d["Gender"].map({1: "male", 2: "female", 3: "other"})
    d["cov_activity"] = d["OnlineActivity"]
    d = d.rename(columns={"interference_t14": "neglect_t14"})        # the same question under another name on day 14
    names = ["mood", "stress", "temptation", "pleasure", "relief", "neglect"]
    covs = ["cov_age", "cov_gender", "cov_activity"]
    days = [d[["id"] + covs + [f"{n}_t{t}" for n in names]].rename(columns={f"{n}_t{t}": n for n in names}).assign(wave=t) for t in range(1, 15)]
    write("oelker_2026_daily_internet_use", pd.concat(days, ignore_index=True), {n: n for n in names}, list(range(10)), ["wave"] + covs)


if __name__ == "__main__":
    main()
