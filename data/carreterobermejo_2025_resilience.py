#!/usr/bin/env python3
# Source: https://zenodo.org/records/15371051
# DOI: 10.5281/zenodo.15371051
# Carretero Bermejo, R. (2025). Resiliencia y bienestar. Diseño experimental complementario [Data set]. Zenodo. https://doi.org/10.5281/zenodo.15371051
# Data: Resiliencia_y_Bienestar.sav
# License: CC BY 4.0 (stated on the deposit)
# Codebook: none
# Students in Spain in an experimental study on resilience and well-being. The file has 255 rows, of which 124 repeat another row on every column; one row of each is kept, 131 people.
# Five instruments, item codes as in the file: R1-R29 psychological well-being (the total is bienestarTOTAL; 1-6), PANAS1-PANAS20 (1-5), TEI1-TEI30 trait emotional intelligence (1-7; the total is IERASGO), RO1-RO9 and R010 (written with a zero in the file) self-esteem (1-4; the total is AUTOESTIMA), RE1-RE14 resilience (1-7; the total is RESILIENCIA).
# Cells outside those ranges (8, 22, 33, 77 and similar) are dropped as typing errors. Totals are left out. Rows that repeat an earlier row on every answer (three or more different values) are left out. The file does not say whether any item was reversed, and no recoded copies are present.
# Item text: not shipped -- no variable labels; value labels only on condition, gender and course. Rosenberg: the item order could not be established (see itemtext_provenance.csv).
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "carreterobermejo_2025_resilience")
FILES = {
    'Resiliencia_y_Bienestar.sav': ('https://zenodo.org/api/records/15371051/files/Resiliencia%20y%20Bienestar.sav/content',
        '1a0be1ab7afba678bb5b1f741993fc2e80de7ec980741ac46623fd2d8d9bdec6'),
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
    import pyreadstat
    d, meta = pyreadstat.read_sav(raw('Resiliencia_y_Bienestar.sav'))
    assert d.shape == (255, 115)
    d = d.drop_duplicates().copy()
    assert len(d) == 131
    d["id"] = range(1, 132)
    d["cov_condition"] = d["Condición"].map({1: "high resilience", 2: "low resilience", 3: "control"})
    d["cov_age"] = d["edad"]
    d["cov_gender"] = d["Sexo1"].map({1: "male", 2: "female", 3: "other"})
    rep = repeated(d, list(d.columns[6:109]))
    print("rows repeating an earlier row on all answers:", int(rep.sum()))
    d = d[rep == 0].copy()
    covs = ["cov_condition", "cov_age", "cov_gender"]
    for table, items, top in [("carreterobermejo_2025_wellbeing", [f"R{i}" for i in range(1, 30)], 6), ("carreterobermejo_2025_panas", [f"PANAS{i}" for i in range(1, 21)], 5),
                              ("carreterobermejo_2025_teique", [f"TEI{i}" for i in range(1, 31)], 7), ("carreterobermejo_2025_rses", [f"RO{i}" for i in range(1, 10)] + ["R010"], 4),
                              ("carreterobermejo_2025_resilience", [f"RE{i}" for i in range(1, 15)], 7)]:
        write(table, d, items, list(range(1, top + 1)), covs)


if __name__ == "__main__":
    main()
