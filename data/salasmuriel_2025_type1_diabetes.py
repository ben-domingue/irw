#!/usr/bin/env python3
# Source: https://zenodo.org/records/15807827
# DOI: 10.5281/zenodo.15807827
# Salas‐Muriel, R., De Santiago‐Herrero, F. J., García‐Mateos, M. M., del Sol Fortea Sevilla, M., Jenaro, C., & Igartua, J. (2025). Stress and Health‐Related Quality of Life in Adults With Type 1 Diabetes: The Mediating Role of Perceived Support and Treatment Adherence. Journal of Clinical Nursing, 35(3), 1373-1381. https://doi.org/10.1111/jocn.70114
# Data: datasetDM1QOL.xlsx
# License: CC BY 4.0 (stated on the deposit)
# Codebook: none
# Spanish adults with type 1 diabetes, 772 rows; 10 rows repeat the row above them in every one of 125 columns and are dropped, leaving 762 people.
# social_support: EAS, 1-4; items 18 and 21 hold the same answers for everyone, so one is a copy; both are left out, 19 items remain.
# quality_of_life: Diabetes Quality of Life measure, Spanish form (EsDQOL), 43 items (CV), 1-5. paid: Problem Areas in Diabetes, 20 items, 0-4. self_care: Self-Care Inventory-Revised (SCI-R), 15 items, 1-5.
# Answers are as in the file; the file's PAID and SCI-R totals are plain sums of these columns.
# Item text: not shipped -- item numbers only; needs the published Spanish scales.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "salasmuriel_2025_type1_diabetes")
FILES = {
    'datasetDM1QOL.xlsx': ('https://zenodo.org/api/records/15807827/files/datasetDM1QOL.xlsx/content',
        'f358cc880e8d5e1c49f099d560429415d45e0fc8efd09a7dca74639ebc0216e1'),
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
    d = pd.read_excel(raw("datasetDM1QOL.xlsx"))
    assert len(d) == 772
    d = d.drop_duplicates().reset_index(drop=True)
    assert len(d) == 762
    assert (d["EAS_18"] == d["EAS_21"]).all()
    d["id"] = range(1, 763)
    d["cov_age"] = d["AGE"]
    d["cov_age_onset"] = d["AGE_ONSET"]
    covs = ["cov_age", "cov_age_onset"]
    write("salasmuriel_2025_social_support", d, [f"EAS_{i}" for i in range(1, 22) if i not in (18, 21)], [1, 2, 3, 4], covs)
    write("salasmuriel_2025_quality_of_life", d, [f"CV_{i}" for i in range(1, 44)], [1, 2, 3, 4, 5], covs)
    write("salasmuriel_2025_paid", d, [f"PAID_{i}" for i in range(1, 21)], [0, 1, 2, 3, 4], covs)
    write("salasmuriel_2025_self_care", d, [f"SCIR_{i}" for i in range(1, 16)], [1, 2, 3, 4, 5], covs)


if __name__ == "__main__":
    main()
