#!/usr/bin/env python3
# Source: https://zenodo.org/records/21475889
# DOI: 10.5281/zenodo.21475889
# Hernández Castro, G. A., & Torres-Vindas, J. A. (2026). Ética e Inteligencia Artificial en la Educación a Distancia [Data set]. Zenodo. https://doi.org/10.5281/zenodo.21475889
# Data: data.xlsx
# License: CC BY 4.0 (stated on the deposit)
# Codebook: the headings give the wording
# 373 students of business administration at the distance university of Costa Rica. Each value was judged from 1 very unpleasant over 2 unpleasant and 3 indifferent to 4 very pleasant. Questions on artificial intelligence: 1 no, 2 maybe, 3 yes; the three true or false questions and the open questions are left out. 21 of the 373 rows on the 76 values equal another row; they hold almost only the highest answer. Campus, working hours and typed answers are not carried over. The sixth block has no name in the headings.
# Item text: shipped (headings; Spanish, English by IRW)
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "hernandezcastro_2026_values")
FILES = {
    'data.xlsx': ('https://zenodo.org/api/records/21475889/files/%C3%A9tica%20e%20Inteligencia%20Artificial-Tavo-jtv.xlsx/content',
        'ebf32dccd7a01e7b0e894c649ef3b4ba42f772a29c9b7da6bd63387fa7de467a'),
}

AI = [85, 86, 87, 88, 89, 90, 91, 92, 94, 95, 96, 97, 98, 99, 100, 102, 106, 109]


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
    assert d.shape == (373, 112)
    heads = [" ".join(str(c).split()) for c in d.columns]
    d.columns = heads
    d["id"] = range(1, 374)
    d["cov_age_group"] = d["Grupo etario"].str.strip()
    d["cov_sex"] = d["Sexo"].map({"Hombre": "male", "Mujer": "female"})
    covs = ["cov_age_group", "cov_sex"]
    words = {"Muy desagradable": 1, "Desagradable": 2, "Indiferente": 3, "Muy agradable": 4}
    for name, a, b in (("useful", 0, 8), ("vital", 13, 28), ("legal", 28, 38), ("aesthetic", 38, 49), ("ethical", 49, 70), ("spiritual", 70, 81)):
        items = {c: re.search(r"\[(.+)\]", c)[1] for c in heads[a:b]}
        for c in items:
            d[c] = d[c].map(words)
        write("hernandezcastro_2026_values_" + name, d, items, [1, 2, 3, 4], covs)
    ask = {heads[i]: f"ia{i}" for i in AI}
    for c in ask:
        d[c] = d[c].str.strip().str.lower().map({"no": 1, "tal vez": 2, "si": 3, "sí": 3})
        assert d[c].notna().sum() > 300, c
    write("hernandezcastro_2026_ai_beliefs", d, ask, [1, 2, 3], covs)


if __name__ == "__main__":
    main()
