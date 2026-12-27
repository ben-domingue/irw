#!/usr/bin/env python3
# Source: https://doi.org/10.34810/DATA221
# DOI: 10.34810/DATA221
# Pestana, J. V., Codina, N. (. M., & Valenzuela, R. (2022). Exploratory and confirmatory factor analyses for the shortened version of WHOQOL-BREF [Data set]. CORA. Repositori de Dades de Recerca. https://doi.org/10.34810/DATA221
# Data: BD_WHOQOL_STUDY_1.xlsx; BD_WHOQOL_STUDY_2.xlsx
# License: CC BY 4.0 (CC BY 4.0 on the CORA. Repositori de Dades de Recerca record)
# Codebook: BD_WHOQOL_STUDY_1_CODES.xlsx; BD_WHOQOL_STUDY_2_CODES.xlsx
# Two Spanish-speaking samples, 968 adults and 1,900 people aged 18-28. WHOQOL-BREF (26 items, 1-5) in both and the Satisfaction With Life Scale (5 items, 1-7) in the second.
# The files hold WHOQOL items 3, 4 and 26 reversed (names ending in rev); they are returned to the answer given (6 - x) and named without rev.
# id is the study number followed by the row position. cov_sex: 1 man, 2 woman, 3 other (study 1 uses 0 man, 1 woman and is recoded to match).
# Item text: not shipped; WHO's terms bar redistribution of the WHOQOL-BREF, and the SWLS wording is not in the deposit.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "pestana_2022_whoqol")
FILES = {
    "BD_WHOQOL_STUDY_1.xlsx": ("https://dataverse.csuc.cat/api/access/datafile/14013?format=original",
        "fcf56431fe31545a45236f8e02a0e360e910c65e62f484c6d717ed4afaac938c"),
    "BD_WHOQOL_STUDY_2.xlsx": ("https://dataverse.csuc.cat/api/access/datafile/14012?format=original",
        "94b08264765a406e74e797485ee91ae4a8181addfe612f2c5fec156d1a2dd035"),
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
    one = pd.read_excel(raw("BD_WHOQOL_STUDY_1.xlsx"))
    two = pd.read_excel(raw("BD_WHOQOL_STUDY_2.xlsx"))
    assert len(one) == 968 and len(two) == 1900
    low = {c.strip().lower(): c for c in one.columns}
    one["cov_age"], one["cov_sex"], one["cov_study"] = one[low["age"]], one[low["sex"]] + 1, 1
    two["cov_age"], two["cov_sex"], two["cov_study"] = two["AGE"], two["SEX"], 2
    for k, x in ((1, one), (2, two)):
        x["id"] = [f"{k}_{i}" for i in range(1, len(x) + 1)]
    d = pd.concat([one, two], ignore_index=True)
    covs = ["cov_age", "cov_sex", "cov_study"]
    rev = (3, 4, 26)
    items = {f"WQL{i:02d}rev" if i in rev else f"WQL{i:02d}": f"WQL{i:02d}" for i in range(1, 27)}
    write("pestana_2022_whoqol_bref", d, items, [1, 2, 3, 4, 5], covs, undo=[f"WQL{i:02d}" for i in rev], top=6)
    write("pestana_2022_swls", two, [f"SWL{i:02d}" for i in range(1, 6)], [1, 2, 3, 4, 5, 6, 7], covs[:2])


if __name__ == "__main__":
    main()
