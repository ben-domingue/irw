#!/usr/bin/env python3
# Source: https://zenodo.org/records/23676008
# DOI: 10.5281/zenodo.23676008
# Marques Silva, E. (2026). MASc - Conjunto de dados de validação da escala de contabilidade mental [Data set]. Zenodo. https://doi.org/10.5281/zenodo.23676008
# Data: DadosCM324ZENODO.xlsx
# License: CC BY 4.0 (stated on the deposit)
# Codebook: none
# Adults in Brazil, 324 people. Mental accounting scale (MASc) validation, ten items CM01-CM10 with two answers coded 1 and 2. The deposit does not say which answer is which; the codes are kept.
# Item text: not shipped -- codes only; the deposit has no questionnaire and no article was found (searched 2026-12-26).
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "marquessilva_2026_mental_accounting")
FILES = {
    'DadosCM324ZENODO.xlsx': ('https://zenodo.org/api/records/23676008/files/DadosCM324ZENODO.xlsx/content',
        '1d8ecee7942485f2588a0b9535eabddde266e46f6443160d996380ad83ed901e'),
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
    d = pd.read_excel(raw('DadosCM324ZENODO.xlsx'))
    assert len(d) == 324
    d["id"] = range(1, 325)
    d["cov_gender"] = d["Sexo"].map({"Feminino": "female", "Masculino": "male"})
    age = {"Menos de 21": "under 21", "De 21 a 30": "21-30", "De 31 a 40": "31-40", "De 41 a 50": "41-50", "De 51 a 60": "51-60", "Igual ou superior a 61": "61 or over"}
    d["cov_age_group"] = d["Idade"].map(lambda v: [b for a, b in age.items() if v.startswith(a)][0])
    d["cov_education"] = d["Escolaridade"]
    write("marquessilva_2026_mental_accounting", d, [f"CM{i:02d}" for i in range(1, 11)], [1, 2], ["cov_gender", "cov_age_group", "cov_education"])


if __name__ == "__main__":
    main()
