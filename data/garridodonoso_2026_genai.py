#!/usr/bin/env python3
# Source: https://zenodo.org/records/25368040
# DOI: 10.5281/zenodo.25368040
# Garrido Donoso, F. V. (2026). INTELIGENCIA ARTIFICIAL GENERATIVA Y ESTRUCTURA EVALUATIVA EN EDUCACIÓN SUPERIOR CHILENA - (FIC-UDP, 2026) [Data set]. Zenodo. https://doi.org/10.5281/zenodo.25368040
# Data: Base_Encuesta_Final_Sin_Filtrar.xlsx
# License: CC BY 4.0 (stated on the deposit)
# Codebook: none
# Answers run 1 to 5. The file has the wording as column headings; the item codes are ours: a word for the block and the position in it. The author does not name the parts of the 18 agreement statements; the three groups follow their content. Percentages of written work and the free text answers are not used.
# Item text: shipped (the column headings are the questions).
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "garridodonoso_2026_genai")
FILES = {
    'Base_Encuesta_Final_Sin_Filtrar.xlsx': ('https://zenodo.org/api/records/25368040/files/Base_Encuesta_Final_Sin_Filtrar.xlsx/content',
        '4c1d92ea7a3e1b55fe1e38105b61ece1ceb0a89f271e7974aeb73d76a3047981'),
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
    d = pd.read_excel(raw('Base_Encuesta_Final_Sin_Filtrar.xlsx'))
    new = {start + i: f"{p}{i + 1}" for p, start, n in [('use', 9, 5), ('delegation', 14, 5), ('relevance', 19, 5), ('skills', 29, 6), ('benefits', 35, 5), ('pressure', 40, 7)] for i in range(n)}
    d.columns = [new.get(i, str(c).strip()) for i, c in enumerate(d.columns)]
    assert len(d) == 482
    d["id"] = range(1, 483)
    d["cov_program"] = d.iloc[:, 1]
    d["cov_age"] = pd.to_numeric(d.iloc[:, 4], errors="coerce")
    d["cov_gender"] = d["Género"].map({"Masculino": "male", "Femenino": "female", "Otro": "other", "No binario": "non-binary"})
    d["cov_teaching_assistant"] = (d.iloc[:, 7] == "Si").astype(int)
    d["cov_paid_ai"] = (d.iloc[:, 8] == "Si").astype(int)
    covs = ['cov_program', 'cov_age', 'cov_gender', 'cov_teaching_assistant', 'cov_paid_ai']
    write("garridodonoso_2026_genai_use", d, [f"use{i}" for i in range(1, 6)], list(range(1, 6)), covs)
    write("garridodonoso_2026_genai_delegation", d, [f"delegation{i}" for i in range(1, 6)], list(range(1, 6)), covs)
    write("garridodonoso_2026_genai_relevance", d, [f"relevance{i}" for i in range(1, 6)], list(range(1, 6)), covs)
    write("garridodonoso_2026_genai_skills", d, [f"skills{i}" for i in range(1, 7)], list(range(1, 6)), covs)
    write("garridodonoso_2026_genai_benefits", d, [f"benefits{i}" for i in range(1, 6)], list(range(1, 6)), covs)
    write("garridodonoso_2026_genai_pressure", d, [f"pressure{i}" for i in range(1, 8)], list(range(1, 6)), covs)


if __name__ == "__main__":
    main()
