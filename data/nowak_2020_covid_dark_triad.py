#!/usr/bin/env python3
# Source: https://osf.io/x54st/
# DOI: 10.1016/j.paid.2020.110232
# Paper: Nowak, Brzóska, Piotrowski, Sedikides, Żemojtel-Piotrowska & Jonason (2020), Personality and Individual Differences 167, 110232.
# Data: OSF_database_PB.sav
# License: CC BY 4.0
# Codebook: none
# 755 adults in Poland during the Covid-19 pandemic. Dark Triad Dirty Dozen (12 items, 1-5),
# Collective Narcissism Scale (8, 1-7), Communal Collective Narcissism Inventory (7, 1-7),
# Covid-19 health beliefs (20, 1-5) and six preventive or stockpiling behaviours (1-4).
# cns6 is worded in the opposite direction and is as answered. Self-rated status is not carried.
# Item text: not shipped -- English translations of all items are the variable labels, answer options the value labels; the survey was in Polish and rights to the wording were not checked.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "nowak_2020_covid_dark_triad")
FILES = {
    "OSF_database_PB.sav": ("https://osf.io/download/zf6r4/",
        "e4042b122cf477db2ee8cf255da84adbe42590bcc1513f0ea875644a05c072a3"),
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
    d, m = pyreadstat.read_sav(raw("OSF_database_PB.sav"))
    assert d.shape == (755, 69), d.shape
    d["id"] = range(1, len(d) + 1)
    d["cov_age"] = d["age"]
    for src in ("sex", "Education"):
        d["cov_" + {"sex": "gender", "Education": "education"}[src]] = d[src].map(m.variable_value_labels[src])
    covs = ["cov_age", "cov_gender", "cov_education"]
    for table, p, n, top in [("dirty_dozen", "DT", 12, 5), ("collective_narcissism", "cns", 8, 7),
                             ("communal_narcissism", "ccni", 7, 7), ("health_beliefs", "HB", 20, 5)]:
        write("nowak_2020_" + table, d, {f"{p}{i}": f"{p}{i}" for i in range(1, n + 1)}, list(range(1, top + 1)), covs)
    acts = ["Decontamination", "Washing", "Home", "Food", "Hygiene", "Protection"]
    write("nowak_2020_covid_behaviours", d, {c: c for c in acts}, [1, 2, 3, 4], covs)


if __name__ == "__main__":
    main()
