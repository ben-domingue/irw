#!/usr/bin/env python3
# Source: https://zenodo.org/records/23857269
# DOI: 10.5281/zenodo.23857269
# Granada, U. d. (2026). Resultados Pruebas Psicométricas sobre Competencias Transversales [Data set]. Zenodo. https://doi.org/10.5281/zenodo.23857269
# Data: data.xlsx
# License: CC BY 4.0 (stated on the deposit)
# Codebook: the headings give the wording
# 804 answer sheets of school students in Spain, 480 before and 324 after a school project (cov_prepost). The file gives no key between the two, so every sheet has its own id and a student may appear twice. The name of the school is not used.
# Item text: not shipped -- the headings hold the Spanish wording; the second block is a version of the Attitudes toward Enterprise test (Athayde) and the source of the first was not traced
# PII: none in the file.
# id is the row position in the source file unless stated above; resp is as recorded unless stated above.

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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "granada_2026_tciem")
FILES = {
    'data.xlsx': ('https://zenodo.org/api/records/23857269/files/results-survey522677%20TODAS%20-PREPARADAS%20-%20centros.xlsx/content',
        'd569ace5bbf9658b6c49595969c2aad31b445e51395d3a56e0c4e5788ef3d449'),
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
    d = pd.read_excel(raw("data.xlsx"))
    assert len(d) == 804
    d["id"] = range(1, 805)
    for a, b in (("prepost", "PREPOST"), ("age", "Edad"), ("sex", "Sexo"), ("stage", "Etapa_educativa"), ("grade", "Curso")):
        d["cov_" + a] = d[b]
    covs = ["cov_prepost", "cov_age", "cov_sex", "cov_stage", "cov_grade"]
    for name, q, k in (("creativity", "G02", 9), ("entrepreneurship", "G03", 22)):
        items = {c: str(c)[:6] for c in d.columns if re.match(q + r"Q\d\d", str(c))}
        assert len(items) == k
        write("granada_2026_tciem_" + name, d, items, [1, 2, 3, 4, 5], covs)


if __name__ == "__main__":
    main()
