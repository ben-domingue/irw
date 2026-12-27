#!/usr/bin/env python3
# Source: https://doi.org/10.25824/redu/AGJ2X6
# DOI: 10.25824/redu/AGJ2X6
# Arruda, D. R., & Bin, A. (2025). Questionário online Ciência Aberta na Unicamp [Data set]. Repositório de Dados de Pesquisa da Unicamp. https://doi.org/10.25824/redu/AGJ2X6
# Data: BASE_SURVEY_encerrado_17_03_2025_Ciência_Aberta_na_Unicamp_respostas_-_REDU.xlsx
# License: CC BY-NC 4.0 (stated on the deposit)
# Codebook: none
# Teachers, researchers and students at Unicamp, Brazil, 397 rows of which 395 agreed to take part. Online questionnaire on open science in seven sections, resp 1-5 as in the file; the file does not give the end labels.
# Items are the section prefix and the position in the section. The questions on satisfaction with a university service were answered by a part of the sample (78-131 people). Unit and comments are left out.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "arruda_2025_open_science")
FILES = {
    'BASE_SURVEY_encerrado_17_03_2025_Ciência_Aberta_na_Unicamp_respostas_-_REDU.xlsx': ('https://redu.unicamp.br/api/access/datafile/17679',
        '3cd4a5a07354280f81e9bfa3dab6c0d7dba3c133a21d20725b24d35571d010a9'),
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
    d = pd.read_excel(raw('BASE_SURVEY_encerrado_17_03_2025_Ciência_Aberta_na_Unicamp_respostas_-_REDU.xlsx'))
    assert len(d) == 397
    head = [" ".join(str(c).split()) for c in d.columns]
    cols = list(d.columns)
    d["id"] = range(1, 398)
    d = d[d[cols[1]].str.startswith("Aceito")].copy()
    assert len(d) == 395
    d["cov_position"] = d[cols[3]]
    for table, a, b, p, top in [
            ('arruda_2025_open_science', 4, 10, 'os', 5),
            ('arruda_2025_open_access', 13, 23, 'oa', 5),
            ('arruda_2025_open_data', 25, 34, 'od', 5),
            ('arruda_2025_citizen_science', 36, 41, 'cs', 5),
            ('arruda_2025_open_education', 43, 48, 'oe', 5),
            ('arruda_2025_research_metrics', 50, 54, 'rm', 5),
            ('arruda_2025_open_science_rewards', 56, 59, 'rw', 5),
    ]:
        assert "comentário" in head[b + 1] or "especifique" in head[b + 1] or b == 59
        write(table, d, {cols[i]: f"{p}{i - a + 1}" for i in range(a, b + 1)}, list(range(1, top + 1)), ["cov_position"])


if __name__ == "__main__":
    main()
