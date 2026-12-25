#!/usr/bin/env python3
# Source: https://zenodo.org/records/24566339
# DOI: 10.5281/zenodo.24566339
# Jurickova, V. (2026). Geopolitical threat, media exposure, and psychological distress [Data set]. Zenodo.
# Data: GEO_DAT.csv
# License: CC BY 4.0 (Zenodo record and README)
# Codebook: README.md in the deposit
# Czech adults, June 2025, 1,279 people.
#   phq8  phq1-8, Patient Health Questionnaire, coded 1-4 in the deposit (0-3 on the usual form)
#   gad7  gad1-7, Generalized Anxiety Disorder scale, coded 1-4 in the deposit
# Sex, education, employment and income are deposited as numbers without a key and are not carried over. Many rows share the
#   same answers because most people report few symptoms on these 15 questions; no row is flagged for it.
# Item text: not shipped -- no item wording in the deposit.
# PII: none; the respondent number is replaced by the row position.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "jurickova_2026_distress")
FILES = {
    "GEO_DAT.csv": ("https://zenodo.org/api/records/24566339/files/GEO_DAT.csv/content",
        "e25d48cb2898bd22ad8a6ecf35569d07a802c174b62201c04340cd53ce7b337c"),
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
    d = pd.read_csv(raw("GEO_DAT.csv"))
    assert len(d) == 1279 and d["id"].is_unique
    d["id"] = range(1, len(d) + 1)
    d["cov_age"] = d["age"]
    write("jurickova_2026_phq8", d, [f"phq{i}" for i in range(1, 9)], [1, 2, 3, 4], ["cov_age"])
    write("jurickova_2026_gad7", d, [f"gad{i}" for i in range(1, 8)], [1, 2, 3, 4], ["cov_age"])


if __name__ == "__main__":
    main()
