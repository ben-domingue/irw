#!/usr/bin/env python3
# Source: https://doi.org/10.25824/redu/4SRLIE
# DOI: 10.25824/redu/4SRLIE
# D'Souza Li, L. F. R., Campos, C. A., & Von Zuben, F. J. (2026). Replication data for: banco de dados de avaliação de clima escola, saúde mental e comportamentos de risco em adolescentes 2019 [Data set]. Repositório de Dados de Pesquisa da Unicamp. https://doi.org/10.25824/redu/4SRLIE
# Data: Tabela_Escolares_adolescentes_2019.xlsx
# License: CC BY-NC 4.0 (stated on the deposit)
# Codebook: none
# Adolescents (11-19 years) at school in Brazil, 413 people, 2019. School climate questionnaire, pergunta1-pergunta104, 1-4; single cells outside 1-4 are typing errors and are dropped.
# Questions 105 onward (other formats) and all scale totals are left out: the other instruments of the file (PHQ-9, CRAFFT, grit) are there only as totals.
# Item text: not shipped -- the columns are numbers only.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "dsouzali_2026_school_climate")
FILES = {
    'Tabela_Escolares_adolescentes_2019.xlsx': ('https://redu.unicamp.br/api/access/datafile/24392?format=original',
        '8c896e4ae531142ac8bf9d3c606048e245b79456eae431d81c1874bb40b0c0c8'),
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
    d = pd.read_excel(raw('Tabela_Escolares_adolescentes_2019.xlsx'))
    assert len(d) == 413
    d["id"] = range(1, 414)
    d["cov_age"] = pd.to_numeric(d["idade"], errors="coerce")
    write("dsouzali_2026_school_climate", d, [f"pergunta{i}" for i in range(1, 105)], [1, 2, 3, 4], ["cov_age"])


if __name__ == "__main__":
    main()
