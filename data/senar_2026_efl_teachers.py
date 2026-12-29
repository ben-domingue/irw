#!/usr/bin/env python3
# Source: https://doi.org/10.34810/DATA3119
# DOI: 10.34810/DATA3119
# Senar Morera, F. (2026). Base de datos sobre motivación docente, autoeficacia, clima de aula y engagement en profesorado de inglés como lengua extranjera [Data set]. CORA. Repositori de Dades de Recerca. https://doi.org/10.34810/DATA3119
# Data: EFL_TeacherMotivation_dataset_v1.csv
# License: CC BY 4.0 (CC BY 4.0 on the CORA. Repositori de Dades de Recerca record)
# Codebook: Readme.txt
# Teachers of English as a foreign language in Spain, 200 people. Intrinsic (8) and extrinsic (10) teaching motivation, institutional support (5), classroom climate (4), self-efficacy (6) and engagement (4), all 1-7. One row that repeats another in every answer is left out.
# Item text: not shipped; the readme describes the scales, not the items.
# PII: free-text columns about the school and training are left out.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "senar_2026_efl_teachers")
FILES = {
    "EFL_TeacherMotivation_dataset_v1.csv": ("https://dataverse.csuc.cat/api/access/datafile/441792?format=original",
        "354adbc84d1f588251f2512b0742a6c95d7c05ff7b85647d67eac847765c38a9"),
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
    d = pd.read_csv(raw("EFL_TeacherMotivation_dataset_v1.csv"))
    assert len(d) == 200
    d["id"] = range(1, 201)
    d = d[~d.drop(columns=["ID", "id"]).duplicated()].copy()
    d["cov_age"], d["cov_gender"], d["cov_education"], d["cov_english_level"] = d["Age"], d["Gender"], d["Level_education"], d["Level_mastering_teaching"]
    covs = ["cov_age", "cov_gender", "cov_education", "cov_english_level"]
    seven = [1, 2, 3, 4, 5, 6, 7]
    write("senar_2026_teaching_motivation", d, [f"Intrinsic_motivation_{i}" for i in range(1, 9)] + [f"Extrinsic_motivation_{i}" for i in range(1, 11)], seven, covs)
    write("senar_2026_institution", d, [f"Institution_{i}" for i in range(1, 6)], seven, covs)
    write("senar_2026_classroom_climate", d, [f"Climate_classroom_{i}" for i in range(1, 5)], seven, covs)
    write("senar_2026_self_efficacy", d, [f"Self_efficacy_{i}" for i in range(1, 7)], seven, covs)
    write("senar_2026_engagement", d, [f"Engagement_{i}" for i in range(1, 5)], seven, covs)


if __name__ == "__main__":
    main()
