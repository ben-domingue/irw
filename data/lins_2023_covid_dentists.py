#!/usr/bin/env python3
# Source: https://doi.org/10.6084/m9.figshare.23528397.v1
# DOI: 10.6084/m9.figshare.23528397.v1
# Lins, L. (2023). This database is part of a comprehensive research that assesses quality of life, burnout, and anxiety among healthcare professionals and healthcare students [Data set]. figshare. https://doi.org/10.6084/m9.figshare.23528397.v1
# Data: Burnout_Brazilian_dentistsfigshare.sav
# License: CC BY 4.0 (CC BY 4.0 on the figshare record)
# Codebook: none
# Dentists in Bahia, Brazil, 251 people. Nine questions about work during the COVID-19 pandemic, 1 never to 5 very frequently.
# Item codes are the column names. The recoded copies (names ending RG), the scale totals (Beck, burnout, WHOQOL) and one question on another set of options are left out.
# Item text: not shipped -- the variable labels are short forms of the questions, not the wording.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "lins_2023_covid_dentists")
FILES = {
    'Burnout_Brazilian_dentistsfigshare.sav': ('https://ndownloader.figshare.com/files/41260293',
        '1aa6137b6b426c86bc941e9d0824e87d4071365a642441bf7d7ac91a863e9343'),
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
    d = pd.read_spss(raw('Burnout_Brazilian_dentistsfigshare.sav'), convert_categoricals=False)
    assert len(d) == 251 and d["NORDEM"].is_unique
    d["id"] = d["NORDEM"].astype(int)
    d["cov_age"] = d["Idade"]
    d["cov_gender"] = d["Sexo"].map({0: "male", 1: "female"})
    items = ["MedoCovid", "TrabalhoExigeMaisNaCovid", "CumpridoTodasTarefas", "SeguroMedProt", "AumentouAlccol",
             "EvitaSuspeitosCovid", "ApoioDosColegas", "CapacitadoAtenderCovid", "DiminuiuQualRelSociais"]
    write("lins_2023_covid_work", d, items, [1, 2, 3, 4, 5], ["cov_age", "cov_gender"])


if __name__ == "__main__":
    main()
