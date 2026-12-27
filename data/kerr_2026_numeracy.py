#!/usr/bin/env python3
# Source: https://zenodo.org/records/22699877
# DOI: 10.5281/zenodo.22699877
# Kerr, J., Freeman, A., Schneider, C. R., Dryhurst, S., & Recchia, G. (2026). Winton Centre Numeracy Dataset [Data set]. Zenodo. https://doi.org/10.5281/zenodo.22699877
# Data: data.csv
# License: CC BY 4.0 (stated on the deposit)
# Codebook: Winton Centre Numeracy Dataset - Codebook.pdf
# 75,688 answers to 59 surveys in 14 countries (2020-2024). People may have taken part in more than one survey; the file has no person code, so id is the row. Berlin Numeracy Test: adaptive, so people saw two or three of the four questions and the others are missing; scored against 25, 30, 20 and 50. Schwartz questions scored against 500, 10 and 0.1, with typed answers such as 0,1 read as numbers; totals equal those of the depositors except for 11 people. Cognitive reflection as scored by the depositors. Rating items are as answered; the reversed copies are not used.
# Item text: shipped for Need for Cognition (codebook; English, the surveys ran in the language of each country). Not shipped for the other scales, which are published and have no grant; the wording is in the codebook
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "kerr_2026_numeracy")
FILES = {
    'data.csv': ('https://zenodo.org/api/records/22699877/files/numeracy_data.csv/content',
        'd52a3af6ccc66c2f52d5d22a836d643b4ccbf9f280f8bfbccd1b8f39a4e44084'),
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
    d = pd.read_csv(raw("data.csv"), low_memory=False)
    assert len(d) == 75688
    d["id"] = range(1, 75689)
    d["cov_survey"] = d["survey_id"]
    d["cov_country"] = d["country_code"]
    d["cov_gender"] = d["DemGen"].map({1: "female", 2: "male", 3: "other"})
    d["cov_age"] = pd.to_numeric(d["DemAge"], errors="coerce")
    d["cov_education"] = d["edu_basic"].map({1: "no degree", 2: "bachelor", 3: "master", 4: "phd"})
    covs = ["cov_survey", "cov_country", "cov_gender", "cov_age", "cov_education"]
    key = {"Num1": 25, "Num2a": 30, "Num2b": 20, "Num3": 50, "Schwartz_num_1": 500, "Schwartz_num_2": 10, "Schwartz_num_3": 0.1}
    for c, k in key.items():
        x = d[c].astype("string").str.replace(",", ".").str.replace(" ", "").str.replace("O", "0").str.replace("..", ".", regex=False)
        x = pd.to_numeric(x.str.extract(r"^(\d*\.?\d+)")[0], errors="coerce")
        d[c] = (x == k).astype(float).where(d[c].notna())
    sch = ["Schwartz_num_1", "Schwartz_num_2", "Schwartz_num_3"]
    has = d["sch_scale"].notna()
    differ = int((d.loc[has, sch].sum(axis=1) != d.loc[has, "sch_scale"]).sum())
    print("Schwartz total differs from the depositors' total for", differ)
    assert differ == 11
    P = "kerr_2026_"
    write(P + "berlin_numeracy", d, ["Num1", "Num2a", "Num2b", "Num3"], [0, 1], covs)
    write(P + "schwartz_numeracy", d, sch, [0, 1], covs)
    write(P + "crt7", d, [f"CRT{i}_cor" for i in range(1, 8)], [0, 1], covs)
    write(P + "crt_alt", d, [f"CRT_alt_{i}_cor" for i in range(1, 7)], [0, 1], covs)
    write(P + "individualism", d, [f"CultCog_in_{i}" for i in range(1, 7)], [1, 2, 3, 4, 5, 6], covs)
    write(P + "hierarchy", d, [f"CultCog_he_{i}" for i in range(1, 7)], [1, 2, 3, 4, 5, 6], covs)
    write(P + "aot10", d, [f"AOT_{i}" for i in range(1, 11)], [1, 2, 3, 4, 5], covs)
    write(P + "need_for_cognition", d, [f"NCT.6_{i}" for i in range(1, 7)], [1, 2, 3, 4, 5], covs)


if __name__ == "__main__":
    main()
