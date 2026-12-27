#!/usr/bin/env python3
# Source: https://doi.org/10.5061/dryad.dv41ns279
# DOI: 10.5061/dryad.dv41ns279
# Orounla, B. R., Tuo, O. N., Salako, K. V., Aheto, J. M. K., & Glèlè Kakaï, R. (2025). Risk perception and impacts of nonconventional medicine on COVID-19 in four West African countries: A partial least squares structural equation modeling (PLS-SEM). Afrika Statistika, 20(2). https://doi.org/10.16929/as/2025.4363.350
# Data: Data_Risk_Perception_Non_Conventional_Medecine2.xlsx
# License: CC0 1.0 (stated on the deposit)
# Codebook: https://datadryad.org/api/v2/files/4513954/download
# 609 people. The two items on non-conventional medicine are not built (too few for a scale). Item names are those of the file.
# Item text: shipped (sheet "metadata" of the file, in English).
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "orounla_2025_covid_risk")
FILES = {
    'Data_Risk_Perception_Non_Conventional_Medecine2.xlsx': ('https://datadryad.org/api/v2/files/4513954/download',
        '51dad32b1ff22ae404a7dc681e0d4e224ff79a92697e0c492016675341b9af76'),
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
    d = pd.read_excel(raw('Data_Risk_Perception_Non_Conventional_Medecine2.xlsx'))
    assert len(d) == 609
    d["id"] = range(1, 610)
    d["cov_country"] = d["Country"]
    d["cov_gender"] = d["Gender"].map({1: "female", 2: "male"})
    d["cov_age"] = d["Age"]
    covs = ["cov_country", "cov_gender", "cov_age"]
    for name, start, n, top in (("feeling", "Risk_Feeling_", 9, 5), ("analysis", "Risk_Analysis_", 3, 5), ("attitude", "Affective_At_", 4, 7), ("trust", "Trust_", 3, 5)):
        write("orounla_2025_covid_risk_" + name, d, [f"{start}{i}" for i in range(1, n + 1)], list(range(1, top + 1)), covs)


if __name__ == "__main__":
    main()
