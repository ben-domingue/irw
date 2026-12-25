#!/usr/bin/env python3
# Source: https://journals.plos.org/plosone/article?id=10.1371/journal.pone.0159086
# DOI: 10.1371/journal.pone.0159086
# Paper: Kruetli, Rosemann, Toernblom & Smieszek (2016), PLOS ONE 11(7), e0159086.
# Data: journal.pone.0159086.s001.csv
# License: CC BY 4.0 (stated on the article page; the data file is the article's own supporting information)
# Codebook: S1 Text of the article (journal.pone.0159086.s006)
# Swiss lay people, general practitioners, medical students and other health professionals, 1,267 people. Fairness of up to nine
#   principles for allocating scarce medical resources in three situations (S1 donor organs, S2 hospital beds in an epidemic,
#   S3 joint replacements), 1 totally unjust to 7 totally just. item is the source column name, situation then
#   principle, with SICK (sickest first) written SICKEST.
# Left out: the forced choice of the fairest principle, the single importance question, and coded religion and background.
# Item text: not shipped in this batch -- the article's S1 File has screenshots of the questionnaire.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "krutli_2016_allocation_fairness")
FILES = {
    "journal.pone.0159086.s001.csv": ("https://journals.plos.org/plosone/article/file?type=supplementary&id=10.1371/journal.pone.0159086.s001",
        "575fd68543e411a71f7bc54e919e36b5636db6953dc77c47108da2074b8c6ccf"),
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
    d = pd.read_csv(raw("journal.pone.0159086.s001.csv"))
    assert len(d) == 1267, d.shape
    d["id"] = range(1, len(d) + 1)
    d["cov_age"] = d["Age"]
    cols = [c for c in d.columns if c[:3] in ("S1_", "S2_", "S3_") and not c.endswith("Fairest")]
    assert len(cols) == 26, cols
    covs = ["cov_age"]
    d["cov_repeated_row"] = repeated(d, cols)
    if d["cov_repeated_row"].any():
        print("repeated rows", int(d["cov_repeated_row"].sum()))
        covs.append("cov_repeated_row")
    items = {c: c.replace("SICK", "SICKEST") for c in cols}      # the short code reads like a covariate name
    write("krutli_2016_allocation_fairness", d, items, [1, 2, 3, 4, 5, 6, 7], covs)


if __name__ == "__main__":
    main()
