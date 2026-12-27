#!/usr/bin/env python3
# Source: https://zenodo.org/records/20069646
# DOI: 10.5281/zenodo.20069646
# Gellor, J. (2026). Dataset for "Cognitive Determinants of Mathematics Achievement Among Pre-Service Teachers: A Structural Equation Modeling Approach" [Data set]. Zenodo. https://doi.org/10.5281/zenodo.20069646
# Data: Data.xlsx
# License: CC BY 4.0 (stated on the deposit)
# Codebook: none
# Tests are scored 0 (wrong) and 1 (right) by the author; the chosen options are in the file too and are not used. The other scales run 1 to 5. The file has three header rows; the item codes are ours: the scale and the item number of the third row. The school is not used.
# 19 later rows that repeat the whole of an earlier row are dropped.
# Item text: not shipped -- the deposit has item numbers only.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "gellor_2026_math")
FILES = {
    'Data.xlsx': ('https://zenodo.org/api/records/20069646/files/Data.xlsx/content',
        'f774a346a1237be146ca24ed5520d52b73caada5b3e2bcdc4d5ad3591417a972'),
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
    d = pd.read_excel(raw('Data.xlsx'), sheet_name="Data", header=None)
    d = d.iloc[3:].reset_index(drop=True)
    new = {start + i: f"{p}{i + 1}" for p, start, n in [('math_', 14, 10), ('geometry_', 35, 10), ('algebra_', 56, 10), ('statistics_', 77, 10), ('numerical_', 160, 5), ('abstract_', 171, 5), ('verbal_', 182, 5), ('self_efficacy_', 88, 10), ('anxiety_', 99, 10), ('coping_', 111, 10), ('classroom_', 122, 10), ('facilities_', 133, 10), ('administration_', 144, 10)] for i in range(n)}
    d.columns = [new.get(i, str(c).strip()) for i, c in enumerate(d.columns)]
    assert len(d) == 1007
    items = sorted(set([f"math_{i}" for i in range(1, 11)]) | set([f"geometry_{i}" for i in range(1, 11)]) | set([f"algebra_{i}" for i in range(1, 11)]) | set([f"statistics_{i}" for i in range(1, 11)]) | set([f"numerical_{i}" for i in range(1, 6)]) | set([f"abstract_{i}" for i in range(1, 6)]) | set([f"verbal_{i}" for i in range(1, 6)]) | set([f"self_efficacy_{i}" for i in range(1, 11)]) | set([f"anxiety_{i}" for i in range(1, 11)]) | set([f"coping_{i}" for i in range(1, 11)]) | set([f"classroom_{i}" for i in range(1, 11)]) | set([f"facilities_{i}" for i in range(1, 11)]) | set([f"administration_{i}" for i in range(1, 11)]))
    d = d[~(d.drop(columns=['0']).duplicated() & (d[items].nunique(axis=1) >= 3))].reset_index(drop=True)
    assert len(d) == 988
    d["id"] = range(1, 989)
    d["cov_gender"] = d["1"].map({1: "male", 2: "female"})
    d["cov_marital_status"] = d["2"].map({1: "married", 2: "single"})
    d["cov_course"] = d["3"].map({1: "elementary education", 2: "secondary education"})
    covs = ['cov_gender', 'cov_marital_status', 'cov_course']
    write("gellor_2026_math_math", d, [f"math_{i}" for i in range(1, 11)], list(range(0, 2)), covs)
    write("gellor_2026_math_geometry", d, [f"geometry_{i}" for i in range(1, 11)], list(range(0, 2)), covs)
    write("gellor_2026_math_algebra", d, [f"algebra_{i}" for i in range(1, 11)], list(range(0, 2)), covs)
    write("gellor_2026_math_statistics", d, [f"statistics_{i}" for i in range(1, 11)], list(range(0, 2)), covs)
    write("gellor_2026_math_numerical", d, [f"numerical_{i}" for i in range(1, 6)], list(range(0, 2)), covs)
    write("gellor_2026_math_abstract", d, [f"abstract_{i}" for i in range(1, 6)], list(range(0, 2)), covs)
    write("gellor_2026_math_verbal", d, [f"verbal_{i}" for i in range(1, 6)], list(range(0, 2)), covs)
    write("gellor_2026_math_self_efficacy", d, [f"self_efficacy_{i}" for i in range(1, 11)], list(range(1, 6)), covs)
    write("gellor_2026_math_anxiety", d, [f"anxiety_{i}" for i in range(1, 11)], list(range(1, 6)), covs)
    write("gellor_2026_math_coping", d, [f"coping_{i}" for i in range(1, 11)], list(range(1, 6)), covs)
    write("gellor_2026_math_classroom", d, [f"classroom_{i}" for i in range(1, 11)], list(range(1, 6)), covs)
    write("gellor_2026_math_facilities", d, [f"facilities_{i}" for i in range(1, 11)], list(range(1, 6)), covs)
    write("gellor_2026_math_administration", d, [f"administration_{i}" for i in range(1, 11)], list(range(1, 6)), covs)


if __name__ == "__main__":
    main()
