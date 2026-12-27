#!/usr/bin/env python3
# Source: https://zenodo.org/records/21070
# DOI: 10.5281/zenodo.21070
# Escate-Portal, G. M. (2012). Niveles de comprensión lectora en alumnos de cuarto grado de primaria de Carmen de la Legua Reynoso - Callao [Data set]. Zenodo. https://doi.org/10.5281/zenodo.21070
# Data: data.sav
# License: CC0 1.0 (stated on the deposit)
# Codebook: variable labels of the file
# 457 pupils in the fourth year of primary school in Callao, Peru; 28 questions scored 1 (right) or 0. The names of the schools and the totals are not used.
# Item text: not shipped -- the variable labels have the question stems of a published reading test (ACL family), no grant found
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "escate_2012_reading")
FILES = {
    'data.sav': ('https://zenodo.org/api/records/21070/files/2012_Escate_Niveles_de_comprension_lectora_en_alumnos_de_cuarto_grado_de_primaria_de_Carmen_de_La_Legua_Reynoso_Callao.sav/content',
        '1e20b5b723ebdc02dfaf171688cfed182e7c982d6e0574c765e7408b83731f7a'),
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
    d = pd.read_spss(raw("data.sav"), convert_categoricals=False)
    assert len(d) == 466
    d["id"] = range(1, 467)
    d["cov_sex"] = d["sexo"].map({1: "male", 2: "female"})
    d["cov_section"] = d["SECCION"].map({1: "A", 2: "B", 3: "C", 4: "D"})
    d["cov_shift"] = d["TURNO"].map({1: "morning", 2: "afternoon"})
    items = list(d.columns[:28])
    assert items[0] == "creesque" and items[-1] == "porqueno28"
    write("escate_2012_reading", d, items, [0, 1], ["cov_sex", "cov_section", "cov_shift"])


if __name__ == "__main__":
    main()
