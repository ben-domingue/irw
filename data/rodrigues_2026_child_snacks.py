#!/usr/bin/env python3
# Source: https://doi.org/10.25824/redu/LDOTVU
# DOI: 10.25824/redu/LDOTVU
# Rodrigues, G. M., & Cazarin, C. B. B. (2026). Dados da avaliação do consumo alimentar de crianças do ensino fundamental I da cidade de Campinas/SP [Data set]. Repositório de Dados de Pesquisa da Unicamp. https://doi.org/10.25824/redu/LDOTVU
# Data: questionario_respostas_REDU.xlsx
# License: CC BY-NC 4.0 (stated on the deposit)
# Codebook: none
# Parents of children aged 6-10 at private schools in Campinas, Brazil, 125 children (the rows below the data are notes on the sample). For 20 kinds of food: on how many of the last five school days the child ate it as a school snack, 0-5. id is the child.
# Items are the prefix and the position in the file. Money, school rules and free text are left out.
# Item text: shipped (column headings).
# Files are the deposit's originals (format=original); the site's download address moves to a storage server that is not always reachable.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "rodrigues_2026_child_snacks")
FILES = {
    'questionario_respostas_REDU.xlsx': ('https://redu.unicamp.br/api/access/datafile/34402?format=original',
        '0eb1edc92112397e64a085bf9bd91d9d03199276ec92ce0538ee2484d8f2df3f'),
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
    d = pd.read_excel(raw('questionario_respostas_REDU.xlsx'), sheet_name="1")
    head = [" ".join(str(c).split()) for c in d.columns]
    cols = list(d.columns)
    d = d[d[cols[0]] == "Sim"].copy()
    assert len(d) == 125
    d["id"] = range(1, 126)
    d["cov_age"] = pd.to_numeric(d[cols[6]].str.extract(r"(\d+)")[0])
    d["cov_gender"] = d[cols[7]].map({"Feminino": "female", "Masculino": "male"})
    assert all(head[i].startswith("Considerando os lanches escolares") for i in range(17, 37)) and not head[16].startswith("Considerando")
    write("rodrigues_2026_child_snacks", d, {cols[i]: f"snack{i - 16}" for i in range(17, 37)}, [0, 1, 2, 3, 4, 5], ["cov_age", "cov_gender"])


if __name__ == "__main__":
    main()
