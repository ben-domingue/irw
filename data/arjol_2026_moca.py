#!/usr/bin/env python3
# Source: https://zenodo.org/records/20556535
# DOI: 10.5281/zenodo.20556535
# Paper: Arjol (2026), MoCA latent profile analysis dataset and reproducible R code, Zenodo.
# Data: LPA_MoCA_dataset.xlsx
# License: CC BY 4.0
# Codebook: none
# Montreal Cognitive Assessment, 28 scored items, 2,326 adults. Items are 0/1 except
# attention_item4 (serial subtraction, 0-3). Item codes are the source column names with moca_ in
# front.
# Not carried: the two unscored learning trials, the cued-recall columns (given only after a
# failed recall), the Memory Index columns (rescaled copies) and the clinical measurements.
# Item text: not shipped -- the Montreal Cognitive Assessment is copyrighted.
# PII: no names, contact details, dates or locations in the file.
# id is the row position in the source file; resp is as recorded unless stated above.

import hashlib
import os
import re
import sys
import urllib.request

import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from irw_validate._checks import run_qc  # noqa: E402

OUT = os.path.join(ROOT, "automated_finding", "irw_output")
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "arjol_2026_moca")
FILES = {
    "LPA_MoCA_dataset.xlsx": ("https://zenodo.org/api/records/20556535/files/LPA_MoCA_dataset.xlsx/content",
        "b998181628cced24b46a5279b4b754952cb97cac858a8a9bbb32aaa82239614e"),
}


def raw(name):
    """Download once, check the sha256, return the local path."""
    url, sha = FILES[name]
    os.makedirs(CACHE, exist_ok=True)
    path = os.path.join(CACHE, name)
    if not os.path.exists(path):
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (research data)"})
        with urllib.request.urlopen(req, timeout=300) as r, open(path, "wb") as fh:
            fh.write(r.read())
    with open(path, "rb") as fh:
        assert hashlib.sha256(fh.read()).hexdigest() == sha, name + " changed at the source"
    return path


def write(table, wide, items, allowed, covs):
    """Melt `items` ({source column: item code}) and write one IRW table."""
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
    long = long[["id", "item", "resp"] + covs].sort_values(["id", "item"])
    assert not long.duplicated(["id", "item"] + (["wave"] if "wave" in covs else [])).any()
    assert long["id"].nunique() >= 100 and long["item"].nunique() == len(items)
    fails = [c for c in run_qc(long, permitted_values=allowed) if c.status == "fail"]
    assert not fails, fails
    os.makedirs(OUT, exist_ok=True)
    long.to_csv(os.path.join(OUT, table + ".csv"), index=False)
    print(f"{table}: {long['id'].nunique()} ids, {long['item'].nunique()} items, {len(long)} rows")


def main():
    d = pd.read_excel(raw("LPA_MoCA_dataset.xlsx"))
    assert d.shape == (2326, 103), d.shape
    d["id"] = range(1, len(d) + 1)
    items = [c for c in d.columns
             if re.fullmatch(r"(visuo_exec|naming|attention|language|abstraction|delayed_recall|orientation)_item\d|verbal_fluency", c)]
    assert len(items) == 28
    d["cov_age"] = d["age_years"]
    d["cov_gender"] = d["sex"].map({0: "male", 1: "female"})          # keys from the deposit's R script
    d["cov_education"] = d["education_level"].map({2: "primary", 3: "secondary", 4: "university"})
    d["cov_long_covid"] = d["long_covid"]
    d["cov_diabetes"] = d["diabetes"]
    write("arjol_2026_moca", d, {c: "moca_" + c for c in items}, [0, 1, 2, 3], ["cov_age", "cov_gender", "cov_education", "cov_long_covid", "cov_diabetes"])


if __name__ == "__main__":
    main()
