#!/usr/bin/env python3
# Source: https://doi.org/10.5061/dryad.wwpzgmsgx
# DOI: 10.5061/dryad.wwpzgmsgx
# Francis, C. (2020). The phantom chorus: birdsong boosts human well-being in protected areas [Data set]. Dryad. https://doi.org/10.5061/dryad.wwpzgmsgx
# Data: survey.csv
# License: CC0 1.0 (stated on the deposit)
# Codebook: readme file of the survey in the deposit
# 665 answers of hikers on two trails in Boulder, Colorado, collected on site; birdsong was played on some days (cov_birdsong). The answer words are coded 1 not at all, 2 very little, 3 a little, 4 somewhat, 5 a fair bit, 6 very much, 7 completely. Some record numbers occur twice, so id is the row.
# Item text: not shipped -- items after a published perceived restorativeness scale for sounds; the file has numbers only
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "francis_2020_perceived_restoration")
FILES = {
    'survey.csv': ('https://zenodo.org/api/records/4135462/files/Ferraro_etal_survey_IdentifyerMasked.csv/content',
        'a69f5d9eedb6da825389c5a691f20328de029c4574a2771430135df85f51539c'),
}


def raw(name):
    """Download once, check the sha256, return the local path."""
    url, sha = FILES[name]
    os.makedirs(CACHE, exist_ok=True)
    path = os.path.join(CACHE, name)
    if not os.path.exists(path):
        req = urllib.request.Request(url, headers={"User-Agent": "irw-pipeline/1.0"})
        with urllib.request.urlopen(req, timeout=1200) as r:
            body = r.read()
        assert hashlib.sha256(body).hexdigest() == sha, name + " changed at the source"
        with open(path, "wb") as fh:
            fh.write(body)
    with open(path, "rb") as fh:
        assert hashlib.sha256(fh.read()).hexdigest() == sha, name + " changed at the source"
    return path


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
    d = pd.read_csv(raw("survey.csv"), encoding="latin1")
    assert len(d) == 665
    d["id"] = range(1, 666)
    d["cov_birdsong"] = d["treatment"].str.strip().map({"Treatment": "played", "Control": "not played"})
    d["cov_trail"] = d["trail"].str.strip()
    d["cov_education"] = d["education"].str.strip()
    items = [f"PR_{i}" for i in range(1, 20)]
    words = ["Not at all", "Very little", "A little", "Somewhat", "A fair bit", "Very much", "Completely"]
    got = {v for c in items for v in d[c].dropna()}
    assert got == set(words)
    for c in items:
        d[c] = d[c].map({w: i for i, w in enumerate(words, 1)})
    write("francis_2020_perceived_restoration", d, items, [1, 2, 3, 4, 5, 6, 7], ["cov_birdsong", "cov_trail", "cov_education"])


if __name__ == "__main__":
    main()
