#!/usr/bin/env python3
# Source: https://zenodo.org/records/19442866
# DOI: 10.5281/zenodo.19442866
# Cremades, R. (2026). Respuestas completas al Cuestionario sobre Lenguaje Inclusivo para Alumnado Universitario (CLIAU) 2021-2025 [Data set]. Zenodo. https://doi.org/10.5281/zenodo.19442866
# Data: data.csv
# License: CC BY 4.0 (stated on the deposit)
# Codebook: CLIAU-2021-2025 - Formularios de Google.pdf
# 1,114 university students in Spain rated how far they agree with three newspaper texts on inclusive language. The other questions have one answer format each and are not used. Free-typed answers are not used.
# Item text: shipped (headings and the questionnaire PDF; Spanish, English by IRW). The three newspaper texts are not reproduced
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "cremades_2026_inclusive_language")
FILES = {
    'data.csv': ('https://zenodo.org/api/records/19442866/files/Respuestas-Cuestionario%20sobre%20Lenguaje%20Inclusivo%20para%20Alumnado%20Universitario-2021-2025.csv/content',
        'ed9bb5fb8366898d2196f3a5e0223bb60e7e92d34c0e9f6557479d2bfb2879e0'),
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
    d = pd.read_csv(raw("data.csv"), sep=";", encoding="utf-8-sig")
    assert len(d) == 1114
    d["id"] = range(1, 1115)
    items = {c: "p" + c[:2] for c in d.columns if re.match(r"1[012]\. ", c)}
    assert list(items.values()) == ["p10", "p11", "p12"]
    for c in items:
        d[c] = d[c].str[0].astype(int)
    d["cov_age"] = pd.to_numeric(d["Edad:"], errors="coerce")
    d["cov_sex"] = d["Sexo:"].str.strip()
    write("cremades_2026_inclusive_language", d, items, [1, 2, 3, 4, 5], ["cov_age", "cov_sex"])


if __name__ == "__main__":
    main()
