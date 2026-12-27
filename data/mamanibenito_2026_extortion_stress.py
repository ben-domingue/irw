#!/usr/bin/env python3
# Source: https://zenodo.org/records/21420371
# DOI: 10.5281/zenodo.21420371
# Mamani Benito, O. J. (2026). Escala de estrés por riesgo de extorsión [Data set]. Zenodo. https://doi.org/10.5281/zenodo.21420371
# Data: Data.xlsx
# License: CC BY 4.0 (stated on the deposit)
# Codebook: none
# Business owners and entrepreneurs in Peru, 1,227 rows. Scale of stress from the risk of extortion, eleven statements (EF1-EF11).
# resp: 1 Completamente en desacuerdo, 2 En desacuerdo, 3 the middle category, 4 De acuerdo, 5 Completamente de acuerdo.
# Rows 320-345 of the file are 26 successive rows of which most repeat the row before them on every column; every row that is identical to the row just above it on all columns is left out.
# Item text: not shipped -- codes only; the deposit has no questionnaire.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "mamanibenito_2026_extortion_stress")
FILES = {
    'Data.xlsx': ('https://zenodo.org/api/records/21420371/files/Data.xlsx/content',
        'eccf4663f4975d2297f49ba71e05f217680b34aa9f2e98fc5fcdd7f2cbebb529'),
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
    d = pd.read_excel(raw('Data.xlsx'))
    assert len(d) == 1227
    d["id"] = range(1, 1228)
    src = [c for c in d.columns if c != "id"]
    same = (d[src].astype(str) == d[src].astype(str).shift()).all(axis=1)
    print("rows identical to the row above:", int(same.sum()))
    d = d[~same].copy()
    items = [f"EF{i}" for i in range(1, 12)]
    lab = {"completamente en desacuerdo": 1, "en desacuerdo": 2, "de acuerdo": 4, "completamente de acuerdo": 5}
    txt = d[items].apply(lambda s: s.str.strip().str.lower())
    mid = sorted(set(txt.stack()) - set(lab))
    assert len(mid) == 1 and mid[0].startswith("ni "), mid
    lab[mid[0]] = 3
    d[items] = txt.apply(lambda s: s.map(lab))
    c = list(d.columns)
    d["cov_gender"] = d["Sexo"].map({"Masculino": "male", "Femenino": "female"})
    d["cov_age"] = pd.to_numeric(d[c[1]], errors="coerce")
    d["cov_education"] = d[c[2]].map({"Primaria": "primary", "Secundaria": "secondary", "Superior": "higher"})
    d["cov_region"] = d[c[3]].map({"Costa": "coast", "Sierra": "highlands", "Selva": "rainforest"})
    d["cov_extorted_before"] = d[c[8]].map({"Si": "yes", "No": "no"})
    write("mamanibenito_2026_extortion_stress", d, items, [1, 2, 3, 4, 5], ["cov_gender", "cov_age", "cov_education", "cov_region", "cov_extorted_before"])


if __name__ == "__main__":
    main()
