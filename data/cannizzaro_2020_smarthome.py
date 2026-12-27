#!/usr/bin/env python3
# Source: https://figshare.com/articles/Trust_in_the_smart_home_findings_from_a_nationally_representative_survey_in_the_UK_dataset_/12068379
# DOI: 10.6084/m9.figshare.12068379
# Cannizzaro, S., Procter, R., Ma, S., & Maple, C. (2020). Trust in the smart home: Findings from a nationally representative survey in the UK. PLOS ONE, 15(5), e0231615. https://doi.org/10.1371/journal.pone.0231615
# Data: dataset.csv
# License: CC BY 4.0 (stated on the deposit)
# Codebook: none
# Each of T8 to T15 is one statement: T8 competence, T9 benevolence, T10 integrity, T11 likelihood and T12 impact of privacy incidents, T13 effect of the Facebook case, T14 likelihood and T15 impact of security incidents.
# The article reads low values as agreement and high values as disagreement for all of them.
# Item text: not shipped -- the file has item codes only; the statements are described in the article but not matched to the exact wording.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "cannizzaro_2020_smarthome")
FILES = {
    'dataset.csv': ('https://ndownloader.figshare.com/files/22180878',
        '300f3d8f39a908f58e7fcaef4ac285a9e0d8919897b7c77a5cc446b0f663838e'),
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
    d = pd.read_csv(raw('dataset.csv'))
    assert len(d) == 2101
    d["id"] = range(1, 2102)
    d["cov_gender_code"] = d["gender"]
    d["cov_age_band"] = d["age"]
    d["cov_education"] = d["edu"]
    covs = ['cov_gender_code', 'cov_age_band', 'cov_education']
    write("cannizzaro_2020_smarthome_trust", d, [f"T{i}" for i in range(8, 16)], list(range(1, 6)), covs)


if __name__ == "__main__":
    main()
