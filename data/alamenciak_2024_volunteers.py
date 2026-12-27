#!/usr/bin/env python3
# Source: https://doi.org/10.5683/SP3/V47GLQ
# DOI: 10.5683/SP3/V47GLQ
# Alamenciak, T. (2024). Survey responses for "Community-based nature initiatives and people: Which aspects of project organization affect volunteer engagement?" [Data set]. Borealis. https://doi.org/10.5683/SP3/V47GLQ
# Data: Anonymized_SurveyResponses.csv
# License: CC0 1.0 (CC0 1.0 on the Borealis record)
# Codebook: README.txt
# Volunteers in community nature projects in Canada, 182 responses, of which about 144 reach the scales. Work engagement for volunteering (9), project leadership (9), group communication and trust (9) and resources (9), all 1-7.
# The first row under the header is the question text and is not data.
# Item text: not shipped; the wording is in the first data row, but the engagement items follow the Utrecht Work Engagement Scale, which may not be copied, and the source of the other three lists is not stated.
# PII: the survey response code is replaced by the row position; ancestry text and region are left out.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "alamenciak_2024_volunteers")
FILES = {
    "Anonymized_SurveyResponses.csv": ("https://borealisdata.ca/api/access/datafile/726551?format=original",
        "f307a219211e5d874e2c4dfebf33e58870bce79582544d62c9adb31e80eacfff"),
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


def write(table, wide, items, allowed, covs, undo=(), top=None, floor=100):
    """Melt `items` ({source column: item code}) and write one IRW table.

    `undo` lists item codes the deposit had reverse-coded; they are returned to the answer given (top - x).
    """
    items = items if isinstance(items, dict) else {c: c for c in items}
    x = wide[list(items) + covs].rename(columns=items).copy()
    x.insert(0, "id", wide["id"])
    long = x.melt(id_vars=["id"] + covs, value_vars=list(dict.fromkeys(items.values())), var_name="item", value_name="resp")
    long["resp"] = pd.to_numeric(long["resp"], errors="coerce")
    long = long.dropna(subset=["resp"])
    bad = ~long["resp"].isin(allowed)
    if bad.any():
        print(table, "dropped", int(bad.sum()), "cells outside the scale:", sorted(long.loc[bad, "resp"].unique())[:8])
    long = long[~bad]
    long["resp"] = long["resp"].astype(int)
    if undo:
        assert set(undo) <= set(long["item"])
        long["resp"] = long["resp"].where(~long["item"].isin(undo), top - long["resp"])
    key = ["id", "item"] + (["wave"] if "wave" in covs else [])
    long = long[["id", "item", "resp"] + covs].sort_values(key)
    assert not long.duplicated(key).any()
    assert long["id"].nunique() >= floor and long["item"].nunique() == len(set(items.values()))
    fails = [c for c in run_qc(long, permitted_values=allowed) if c.status == "fail"]
    assert not fails, fails
    os.makedirs(OUT, exist_ok=True)
    long.to_csv(os.path.join(OUT, table + ".csv"), index=False)
    print(f"{table}: {long['id'].nunique()} ids, {long['item'].nunique()} items, {len(long)} rows")


def main():
    d = pd.read_csv(raw("Anonymized_SurveyResponses.csv")).iloc[1:].copy()
    assert len(d) == 182 and d["ResponseId"].is_unique
    d["id"] = range(1, 183)
    seven = [1, 2, 3, 4, 5, 6, 7]
    for q, name in ((13, "engagement"), (14, "leadership"), (15, "group_trust"), (16, "resources")):
        write(f"alamenciak_2024_{name}", d, [f"Q{q}_{i}" for i in range(1, 10)], seven, [])


if __name__ == "__main__":
    main()
