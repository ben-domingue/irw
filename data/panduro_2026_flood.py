#!/usr/bin/env python3
# Source: https://zenodo.org/records/19368526
# DOI: 10.5281/zenodo.19368526
# Panduro, T. E. (2026). Questionnaire Survey on Perceived Flood Risk [Data set]. Zenodo. https://doi.org/10.5281/zenodo.19368526
# Data: data.csv
# License: CC BY 4.0 (stated on the deposit)
# Codebook: Endelig_survey_(regn).pdf of the deposit (Danish questionnaire)
# 2,565 residents of Denmark in a survey on flood risk. Effectiveness runs from 1 (very effective) to 6 (not effective at all); do not know (7) is missing. The payment questions depend on the bid shown and are not used. Free-typed household answers are not used; four of them hold a street name, typed where the number of people was asked.
# Item text: shipped for the flood measures (Danish questionnaire, English by IRW). Not shipped for the PSS-10
# PII: four street names typed into the household size question (not carried over); age and municipality are given in groups only.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "panduro_2026_flood")
FILES = {
    'data.csv': ('https://zenodo.org/api/records/19368526/files/survey_share_anonymized.csv/content',
        '22308a1183397c9927561a75b48c92ffa3b3fe935b507f3e57d6d82e33215584'),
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
    d = pd.read_csv(raw("data.csv"), encoding="latin1", low_memory=False)
    assert len(d) == 2565
    d["id"] = range(1, 2566)
    d["cov_income_group"] = d["income_group"]
    d["cov_birth_cohort"] = d["birth_cohort"]
    covs = ["cov_income_group", "cov_birth_cohort"]
    write("panduro_2026_flood_measures", d, [f"s_{i}" for i in range(48, 54)], [1, 2, 3, 4, 5, 6], covs)
    write("panduro_2026_flood_pss10", d, [f"s_{i}" for i in range(69, 79)], [1, 2, 3, 4, 5], covs)


if __name__ == "__main__":
    main()
