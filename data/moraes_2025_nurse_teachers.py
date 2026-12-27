#!/usr/bin/env python3
# Source: https://doi.org/10.25824/redu/DVH35R
# DOI: 10.25824/redu/DVH35R
# Moraes, B. F. M., & De Martino, M. M. F. (2025). Conjunto de dados relativos a pesquisas de qualidade de sono, qualidade de vida e estresse ocupacional entre enfermeiros docentes [Data set]. Repositório de Dados de Pesquisa da Unicamp. https://doi.org/10.25824/redu/DVH35R
# Data: Dados_Brutos_Questionários.xlsx
# License: CC BY-NC 4.0 (stated on the deposit)
# Codebook: none
# Nurses who teach, Brazil, 162 people. Epworth Sleepiness Scale (ess_1-ess_8, 0-3), Job Stress Scale (jss_1-jss_17, 1-4), WHOQOL-BREF (wq_1-wq_26, 1-5) and the 0-3 items of the Pittsburgh Sleep Quality Index (psqi_5_a-psqi_5_j, psqi_6-psqi_9), codes as in the raw file.
# The Job Stress Scale answers are the raw ones; the deposit's other file holds a copy with reversed items. The clock times and minutes of the PSQI (items 1-4) and the bed-partner questions are not used. State, medication and all free text are left out.
# Item text: not shipped -- the Portuguese versions of these published instruments are not in the deposit; codes only.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "moraes_2025_nurse_teachers")
FILES = {
    'Dados_Brutos_Questionários.xlsx': ('https://redu.unicamp.br/api/access/datafile/18655?format=original',
        'cc160fe44ebb2fd1bcf6d1b96934643a327c3498dbbe5ed76ebba3fa15e2929f'),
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
    d = pd.read_excel(raw('Dados_Brutos_Questionários.xlsx'), sheet_name="Plan1")
    assert len(d) == 162
    d["id"] = range(1, 163)
    d["cov_age"] = pd.to_numeric(d["idade"], errors="coerce")
    psqi = [f"psqi_5_{c}" for c in "abcdefghij"] + [f"psqi_{i}" for i in range(6, 10)]
    for table, items, allowed in [("moraes_2025_ess", [f"ess_{i}" for i in range(1, 9)], [0, 1, 2, 3]), ("moraes_2025_jss", [f"jss_{i}" for i in range(1, 18)], [1, 2, 3, 4]),
                                  ("moraes_2025_whoqol_bref", [f"wq_{i}" for i in range(1, 27)], [1, 2, 3, 4, 5]), ("moraes_2025_psqi", psqi, [0, 1, 2, 3])]:
        write(table, d, items, allowed, ["cov_age"])


if __name__ == "__main__":
    main()
