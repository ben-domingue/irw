#!/usr/bin/env python3
# Source: https://doi.org/10.60895/REDATA/QISYM1
# DOI: 10.60895/REDATA/QISYM1
# Trías Seferian, D., Eiroa, C., & Manchini, N. (2025). Autorregulación de la práctica docente: datos de autorregulación docente, bienestar docente y emociones académicas en estudiantes de magisterio [Data set]. REDATA. https://doi.org/10.60895/REDATA/QISYM1
# Data: datos_ARD.csv
# License: CC BY 4.0 (CC BY 4.0 on the REDATA record)
# Codebook: none
# Teachers in Uruguay, 175 people. Self-regulation of teaching practice (15, 1-7), teacher well-being (16, 1-5), implicit theories items ITE (3, 1-6) and BP items on teaching (6, 1-6).
# Reversed copies (names ending in R), means and open answers are left out.
# Item text: not shipped; the file has item codes only.
# PII: open answers are left out.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "trias_2025_teacher_regulation")
FILES = {
    "datos_ARD.csv": ("https://redata.anii.org.uy/api/access/datafile/2252?format=original",
        "6206e4f6e477715b8d535d50d1f843abd0fb9ffae2acd0cd09e702c80af7a1fa"),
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
    d = pd.read_csv(raw("datos_ARD.csv"))
    assert len(d) == 175
    d["id"] = range(1, 176)
    d["cov_sex"], d["cov_age"], d["cov_years_teaching"] = d["sexo"], d["edad"], d["a_docencia"]
    covs = ["cov_sex", "cov_age", "cov_years_teaching"]
    write("trias_2025_teaching_regulation", d, [f"ARD_{i:02d}" for i in range(1, 16)], [1, 2, 3, 4, 5, 6, 7], covs)
    write("trias_2025_teacher_wellbeing", d, [f"BD_pf_{i:02d}" for i in range(1, 17)], [1, 2, 3, 4, 5], covs)
    write("trias_2025_ite", d, [f"ITE_{i}" for i in (13, 14, 15)], [1, 2, 3, 4, 5, 6], covs)
    write("trias_2025_bp", d, [f"BP_{i:02d}" for i in (1, 2, 5, 7, 10, 14)], [1, 2, 3, 4, 5, 6], covs)


if __name__ == "__main__":
    main()
