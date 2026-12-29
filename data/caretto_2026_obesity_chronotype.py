#!/usr/bin/env python3
# Source: https://zenodo.org/records/23686268
# DOI: 10.5281/zenodo.23686268
# Caretto, A., Tubili, C., Pintus, S., Petroni, M. L., Zuliani, P., Morabito, S., et al. (2026). Chrononutrition and Chronotype in Patients with Obesity: A Nationwide Survey of Italian Obesity Day Centers [Data set]. Zenodo. https://doi.org/10.5281/zenodo.23686268
# Data: questionnaires.xlsx
# License: CC BY 4.0 (stated on the deposit)
# Codebook: https://zenodo.org/api/records/23686268/files/Chrononutrition_and_Chronotype_in_Patients_with_Obesity-A%20Nationwide_Survey_of_Italian_Obesity_Day_Centers.xlsx/content
# Patients of 19 obesity day centres in Italy, 926 questionnaires. The item code is the question number in the file.
# Morningness-eveningness, reduced form, 5 items (dom75 to dom79), a higher answer is more of a morning type; dom76 and dom79 have 4 options, the others 5.
# Seasonality, 3 items (dom56 to dom58): how much appetite, energy and weight change with the seasons, 1 not at all to 5 very much.
# 0 means no answer and is left out. Left out: single questions about meals, sleep and treatment. Centre, province, region and interview date are not used.
# Item text: not shipped -- the Italian wording is in the sheet Domande, but both sets come from published questionnaires with no grant found.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "caretto_2026_obesity_chronotype")
FILES = {
    'questionnaires.xlsx': ('https://zenodo.org/api/records/23686268/files/Chrononutrition_and_Chronotype_in_Patients_with_Obesity-A%20Nationwide_Survey_of_Italian_Obesity_Day_Centers.xlsx/content',
        '7ede4b041907e510d9473027b781c8dfaa0d84dc84b29c36e22b161c4d5f4062'),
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
    d = pd.read_excel(raw("questionnaires.xlsx"), sheet_name="Questionari")
    assert len(d) == 926 and d["id"].is_unique
    d["id"] = range(1, 927)
    d["cov_gender"] = d["dom1"].map({1: "male", 2: "female"})
    d["cov_age"] = d["dom2"].where(d["dom2"] > 0).astype("Int64")
    covs = ["cov_gender", "cov_age"]
    rmeq = [f"dom{i}" for i in range(75, 80)]
    season = [f"dom{i}" for i in range(56, 59)]
    d[rmeq + season] = d[rmeq + season].where(d[rmeq + season] > 0)
    write("caretto_2026_rmeq", d, rmeq, [1, 2, 3, 4, 5], covs)
    write("caretto_2026_seasonality", d, season, [1, 2, 3, 4, 5], covs)


if __name__ == "__main__":
    main()
