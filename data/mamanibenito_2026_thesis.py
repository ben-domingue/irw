#!/usr/bin/env python3
# Source: https://zenodo.org/records/18292203
# DOI: 10.5281/zenodo.18292203
# Mamani-Benito, O. (2026). Escala de Percepción de Estilos de Asesoría de Tesis [Data set]. Zenodo. https://doi.org/10.5281/zenodo.18292203
# Data: Data_EPEAT.xlsx
# License: CC BY 4.0 (stated on the deposit)
# Codebook: none
# University students and graduates in Peru who wrote a thesis, 514 people. Three instruments, item codes as in the file:
# EAT_1-EAT_16 perceived thesis supervision styles (the author's own scale, 1-5), DASS_1-DASS_21 the DASS-21 (stored 1-4, that is the usual 0-3 plus one, and kept as stored), EMAT_1-EMAT_20 (1-4), a scale the deposit's glossary covers only by its answer labels.
# Covariate codes are read from the glossary sheet. Rows that repeat an earlier row on every answer (three or more different values) are left out.
# Item text: supervision styles shipped (glossary sheet, the authors' own scale); DASS-21 shipped in English (the Spanish version is not named); EMAT not shipped, no wording in the deposit.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "mamanibenito_2026_thesis")
FILES = {
    'Data_EPEAT.xlsx': ('https://zenodo.org/api/records/18292203/files/Data%20EPEAT.xlsx/content',
        'cdbc477009cdbb44e58ed5619dc22a8029250bbcca213d79db2c69281bd63f14'),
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
    d = pd.read_excel(raw('Data_EPEAT.xlsx'), sheet_name="Datos")
    assert len(d) == 514
    c = list(d.columns)
    assert c[1].strip() == "Sexo" and c[5].startswith("Fuiste") and c[9].startswith("¿Pudiste")
    d["id"] = range(1, 515)
    d["cov_age"] = d[c[0]]
    d["cov_gender"] = d[c[1]].map({1: "male", 2: "female"})
    d["cov_region"] = d[c[2]].map({1: "highlands", 2: "coast", 3: "rainforest"})
    d["cov_university"] = d[c[3]].map({1: "private", 2: "public"})
    d["cov_supervisor_gender"] = d[c[5]].map({1: "male", 2: "female"})
    rep = repeated(d, c[11:68])
    print("rows repeating an earlier row on all answers:", int(rep.sum()))
    d = d[rep == 0].copy()
    covs = ["cov_age", "cov_gender", "cov_region", "cov_university", "cov_supervisor_gender"]
    write("mamanibenito_2026_supervision", d, [f"EAT_{i}" for i in range(1, 17)], [1, 2, 3, 4, 5], covs)
    write("mamanibenito_2026_dass21", d, [f"DASS_{i}" for i in range(1, 22)], [1, 2, 3, 4], covs)
    write("mamanibenito_2026_emat", d, [f"EMAT_{i}" for i in range(1, 21)], [1, 2, 3, 4], covs)


if __name__ == "__main__":
    main()
