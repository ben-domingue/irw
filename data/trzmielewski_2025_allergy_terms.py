#!/usr/bin/env python3
# Source: https://zenodo.org/records/15547217
# DOI: 10.5281/zenodo.15547217
# Trzmielewski, M., & Caimmi, D. (2025). Données du questionnaire ALLERGIDOC, relatives à l'étude des pratiques informationnelles et langagières des usagers de soins de santé en allergologie [Data set]. Zenodo. https://doi.org/10.5281/zenodo.15547217
# Data: data.xlsx
# License: CC BY 4.0 (stated on the deposit)
# Codebook: legend on the sheet Evaluation experts
# 206 patients and parents of patients of an allergy clinic in Montpellier, France. Experts rated what people wrote for ten allergy terms. Recoded to 0 wrong, 1 partly right, 2 right; no answer (3 in the file) is missing. For the first 25 people the term Anaphylaxie was not usable and is missing.
# Item text: not shipped -- the file has short names of the terms, not the question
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "trzmielewski_2025_allergy_terms")
FILES = {
    'data.xlsx': ('https://zenodo.org/api/records/15547217/files/Donn%C3%A9es%20enqu%C3%AAte_Trzmielewski%20et%20al.%202025.xlsx/content',
        'adf8148aafcbbcda9171fff015b370a9c9f13438154698b43b876ff1124c9ea3'),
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
    d = pd.read_excel(raw("data.xlsx"), sheet_name="Evaluation experts")
    d = d[d["Numero"].astype(str).str.match(r"[A-Z]+\d+")].reset_index(drop=True)
    assert len(d) == 206
    d["id"] = range(1, 207)
    items = ["Urticaire", "Asthme", "RhiniteA", "TestCutan", "Antihista", "Anaphyla", "Allergene", "IgE", "Desensibi", "ReactionA"]
    d[items] = d[items].apply(lambda s: s.map({0: 0, 2: 1, 1: 2}))
    write("trzmielewski_2025_allergy_terms", d, items, [0, 1, 2], [])


if __name__ == "__main__":
    main()
