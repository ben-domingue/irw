#!/usr/bin/env python3
# Source: https://researchdata.up.ac.za/articles/dataset/35262436
# DOI: 10.25403/UPresearchdata.35262436
# Oosthuizen, T., Olckers, C., & van der Ross, R. (2026). The relationship among positive and negative career shocks, career adaptability, proactive personality and subjective career success within the South African context [Data set]. University of Pretoria. https://doi.org/10.25403/UPresearchdata.35262436
# Data: M1_Thesis_SPSS_Dataset.sav
# License: CC BY 4.0 (stated on the deposit)
# Codebook: Code Book.xlsx of the deposit
# The file with all 417 rows is used; the authors analysed 400 of them. Rows with no answers fall out. Career satisfaction runs from agreement to disagreement in this file (its items correlate negatively with life satisfaction) and is turned the way the authors turned it in their analysis file, so a high answer is satisfaction. The consistency of interest items of the grit scale are as answered. The free-typed occupation and "other" answers are not used.
# Item text: not shipped -- Code Book.xlsx has the wording of the career shocks items (half from Ali et al. 2020), the Satisfaction With Life Scale, the Career Adapt-Abilities Scale short form and the Short Grit Scale, all published scales; career satisfaction and proactive personality are not in the codebook
# PII: none used; the free-typed occupation is left out.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "oosthuizen_2026_career")
FILES = {
    'M1_Thesis_SPSS_Dataset.sav': ('https://ndownloader.figshare.com/files/72394852',
        'f8eedd06cbbc2d6479802c0c8d9ff492e679bcc3430f3dc06a6b7216ec27cee8'),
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
    d = pd.read_spss(raw("M1_Thesis_SPSS_Dataset.sav"), convert_categoricals=False)
    assert len(d) == 417
    d["id"] = range(1, len(d) + 1)
    d["cov_age"] = pd.to_numeric(d["Age"], errors="coerce").where(lambda a: a.between(18, 99))
    d["cov_gender"] = d["Gender"].map({1: "male", 2: "female", 3: "non-binary or third gender"})
    d["cov_race"] = d["Race"].map({1: "Black", 2: "Coloured", 3: "Indian", 4: "White", 5: "other"})
    d["cov_education"] = d["EduLevel"].map({1: "matric or grade 12", 2: "diploma or certificate", 3: "bachelor's degree", 4: "honours degree", 5: "master's degree", 6: "doctoral degree", 7: "other"})
    covs = ["cov_age", "cov_gender", "cov_race", "cov_education"]
    five, seven = list(range(1, 6)), list(range(1, 8))
    t = "oosthuizen_2026_career_"
    write(t + "positive_shocks", d, [f"PCS_{i}" for i in range(1, 9)], five, covs)
    write(t + "negative_shocks", d, [f"NCS_{i}" for i in range(1, 9)], five, covs)
    write(t + "swls", d, [f"SWLS_{i}" for i in range(1, 6)], seven, covs)
    cs = [f"CS_{i}" for i in range(1, 6)]
    write(t + "satisfaction", d, cs, five, covs, undo=cs, top=6)
    write(t + "adaptability", d, [f"{a}_0{i}" for a in ("CON", "COL", "CUR", "COF") for i in (1, 2, 3)], five, covs)
    write(t + "grit", d, [f"{a}_{i}" for a in ("GCI", "GPE") for i in range(1, 5)], five, covs)
    write(t + "proactivity", d, [f"PP_{i}" for i in range(1, 7)], seven, covs)


if __name__ == "__main__":
    main()
