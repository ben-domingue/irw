#!/usr/bin/env python3
# Source: https://doi.org/10.5061/dryad.931zcrk1p
# DOI: 10.5061/dryad.931zcrk1p
# Lindemann-Matthies, P., Gellesch, T., & Matthies, D. (2026). Data from: One questionnaire - two points in time: Has plant species knowledge of laypeople changed over a period of 20 years? [Data set]. Dryad. https://doi.org/10.5061/dryad.931zcrk1p
# Data: Data_Publication.xlsx
# License: CC0 1.0 (stated on the deposit)
# Codebook: none
# Laypeople in Germany name 15 wild plants from photographs, 1,558 people in 2002, 2022 and 2023 (different people each time).
# resp is 1 for a correct name, 0 otherwise; the file splits 0 into confused and unknown, which is left out.
# Gender is coded 0/1 without a key and is left out.
# Item text: not shipped -- the stimuli are photographs and the deposit numbers the species without naming them.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "lindemannmatthies_2026_plant_species")
FILES = {
    'Data_Publication.xlsx': ('https://datadryad.org/api/v2/files/4724809/download',
        '62451004609b1409706bc8a882c618f800ace1d246e8cdfda7e1d39d7283a469'),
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
    d = pd.read_excel(raw("Data_Publication.xlsx"))
    assert len(d) == 1558 and d["Number"].is_unique
    d["id"] = d["Number"]
    d["cov_age"] = d["Age"]
    d["cov_year"] = d["Year"]
    d["cov_mode"] = d["Type"].map({"FaceToFace": "face to face", "Online": "online"})
    write("lindemannmatthies_2026_plant_species", d, {f"Spec{i}Correct": f"Spec{i}" for i in range(1, 16)}, [0, 1],
          ["cov_age", "cov_year", "cov_mode"])


if __name__ == "__main__":
    main()
