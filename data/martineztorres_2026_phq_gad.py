#!/usr/bin/env python3
# Source: https://doi.org/10.6084/m9.figshare.34721628.v1
# DOI: 10.6084/m9.figshare.34721628.v1
# Martínez Torres, J. L. (2026). Prevalencia y comorbilidad de síntomas de ansiedad y depresión en estudiantes universitarios cubanos [Data set]. figshare. https://doi.org/10.6084/m9.figshare.34721628.v1
# Data: BD_ansiedad_depresión.xlsx
# License: CC BY 4.0 (CC BY 4.0 on the figshare record)
# Codebook: none
# Cuban university students, 821 people. PHQ-9 and GAD-7, each item 0-3. Totals and severity classes are left out.
# The same author's Cuba and Ecuador study (figshare 31445362, martineztorres_2026_stressors) is another sample.
# Item text: shipped in the official English; the deposit has item numbers only and does not name the Spanish version.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "martineztorres_2026_phq_gad")
FILES = {
    'BD_ansiedad_depresión.xlsx': ('https://ndownloader.figshare.com/files/70411770',
        '21ec3c60528b5319d4cb57af7c597a377a6fd650bb20920a9484707914d219b2'),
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
    d = pd.read_excel(raw('BD_ansiedad_depresión.xlsx'))
    assert len(d) == 821 and d["ID"].is_unique
    d["id"] = d["ID"]
    d["cov_age"] = d["Edad"]
    d["cov_gender"] = d["Genero"].map({"Femenino": "female", "Masculino": "male"})
    d["cov_occupation"] = d["Ocupacion"].map({"Estudia": "studies", "Estudia y Trabaja": "studies and works"})
    covs = ["cov_age", "cov_gender", "cov_occupation"]
    assert d["cov_gender"].notna().all() and d["cov_occupation"].notna().all()
    write("martineztorres_2026_cuba_phq9", d, [f"PHQ{i}" for i in range(1, 10)], [0, 1, 2, 3], covs)
    write("martineztorres_2026_cuba_gad7", d, [f"GAD{i}" for i in range(1, 8)], [0, 1, 2, 3], covs)


if __name__ == "__main__":
    main()
