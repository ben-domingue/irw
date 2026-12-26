#!/usr/bin/env python3
# Source: https://zenodo.org/records/24948157
# DOI: 10.5281/zenodo.24948157
# Anonymous (2026). Advertising avoidance, psychological ownership, intrusiveness and irritation amongst users exposed to clothing adverts on social media in Peru [Data set]. Zenodo. https://doi.org/10.5281/zenodo.24948157
# Data: data_anonymized.csv
# License: CC BY 4.0 (stated on the deposit)
# Codebook: https://zenodo.org/api/records/24948157/files/codebook.csv/content
# 333 adults in Peru; the depositor gives no name. All items 1-5: psychological ownership of social media (HP, CK, EE, ES, MC, 12),
# advertising invasiveness (IPA and SIN, 5; the codebook calls IPA AIN), advertising avoidance (CAA, BAA, AAA, 10), social influence (ISI, NSI, 7),
# advertising irritation (AI, 5).
# cov_repeated_row marks later rows that repeat an earlier row's answers to all items of the tables below.
# Item text: not shipped -- the Spanish wording is in the deposit's codebook; the source instruments have not been cleared.
# PII: none in the file.
# id is the row position in the source file unless stated above; resp is as recorded unless stated above.

import hashlib
import os
import sys
import urllib.request

import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from irw_validate._checks import run_qc  # noqa: E402

OUT = os.path.join(ROOT, "automated_finding", "irw_output")
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "anonymous_2026_ad_avoidance")
FILES = {
    'data_anonymized.csv': ('https://zenodo.org/api/records/24948157/files/data_anonymized.csv/content',
        'bd174769923ef272e5fdbc448af55723c5aa3406ca607ce88dfa11c2ccb4f023'),
}


def raw(name):
    """Download once, check the sha256, return the local path."""
    url, sha = FILES[name]
    os.makedirs(CACHE, exist_ok=True)
    path = os.path.join(CACHE, name)
    if not os.path.exists(path):
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (research data)"})
        with urllib.request.urlopen(req, timeout=300) as r:
            body = r.read()
        assert hashlib.sha256(body).hexdigest() == sha, name + " changed at the source"
        with open(path, "wb") as fh:
            fh.write(body)
    with open(path, "rb") as fh:
        assert hashlib.sha256(fh.read()).hexdigest() == sha, name + " changed at the source"
    return path


def repeated(d, cols):
    """1 for a later row that repeats an earlier row's answers to all of `cols` (3 or more distinct values)."""
    x = d[cols].apply(pd.to_numeric, errors="coerce")
    return (x.duplicated() & (x.nunique(axis=1) >= 3) & (x.notna().sum(axis=1) >= 20)).astype(int)


def write(table, wide, items, allowed, covs, undo=(), top=None):
    """Melt `items` ({source column: item code}) and write one IRW table.

    `undo` lists item codes the deposit had reverse-coded; they are returned to the answer given (top - x).
    """
    items = items if isinstance(items, dict) else {c: c for c in items}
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
    if undo:
        assert set(undo) <= set(long["item"])
        long["resp"] = long["resp"].where(~long["item"].isin(undo), top - long["resp"])
    long = long[["id", "item", "resp"] + covs].sort_values(["id", "item"] + (["wave"] if "wave" in covs else []))
    assert not long.duplicated(["id", "item"] + (["wave"] if "wave" in covs else [])).any()
    assert long["id"].nunique() >= 100 and long["item"].nunique() == len(items)
    fails = [c for c in run_qc(long, permitted_values=allowed) if c.status == "fail"]
    assert not fails, fails
    os.makedirs(OUT, exist_ok=True)
    long.to_csv(os.path.join(OUT, table + ".csv"), index=False)
    print(f"{table}: {long['id'].nunique()} ids, {long['item'].nunique()} items, {len(long)} rows")


def main():
    d = pd.read_csv(raw("data_anonymized.csv"), sep=";", encoding="utf-8-sig")
    d = d[d["HP1"].notna()].reset_index(drop=True)
    assert d.shape == (333, 46)
    d["id"] = range(1, 334)
    d["cov_age_group"] = d["Age (years)"]
    d["cov_gender"] = d["Gender"].str.lower()
    d["cov_education"] = d["Education level"]
    d["cov_ad_exposure"] = d["Frequency of Exposure to Clothing Advertisements on Social Media"]
    d["cov_platform"] = d["Main Social Media Platform for Ad Exposure"]
    ALL = list(d.columns[7:46])
    d["cov_repeated_row"] = repeated(d, ALL)
    sets = [("social_media_ownership", ("HP", "CK", "EE", "ES", "MC"), 12), ("ad_invasiveness", ("IPA", "SIN"), 5),
            ("ad_avoidance", ("CAA", "BAA", "AAA"), 10), ("social_influence", ("ISI", "NSI"), 7), ("ad_irritation", ("AI",), 5)]
    for name, stems, n in sets:
        cols = [c for c in ALL if c.startswith(stems)]
        assert len(cols) == n, name
        write(f"anonymous_2026_{name}", d, cols, [1, 2, 3, 4, 5],
              ["cov_age_group", "cov_gender", "cov_education", "cov_ad_exposure", "cov_platform", "cov_repeated_row"])


if __name__ == "__main__":
    main()
