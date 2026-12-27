#!/usr/bin/env python3
# Source: https://doi.org/10.25824/redu/17EUGK
# DOI: 10.25824/redu/17EUGK
# Guirardello, E. B., & Jesus, M. V. N. (2022). Ambiente de prática da enfermagem, clima de segurança, satisfação no trabalho e resultados assistenciais na atenção primária: uma abordagem de métodos mistos [Data set]. Repositório de Dados de Pesquisa da Unicamp. https://doi.org/10.25824/redu/17EUGK
# Data: Banco_Dados_Projeto_FAPESP-1.xlsx
# License: CC BY-NC 4.0 (stated on the deposit)
# Codebook: none
# Nursing staff in primary care, Brazil, 148 people. Practice Environment Scale (pes_1-pes_24, 1-4), job satisfaction (sat_trab1-sat_trab5, 1-5) and patient safety climate in primary care (PCSafe_1a-PCSafe_5h, 28 items, 1-7), codes as in the file.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "guirardello_2022_primary_care")
FILES = {
    'Banco_Dados_Projeto_FAPESP-1.xlsx': ('https://redu.unicamp.br/api/access/datafile/3945',
        '1b9cf759e72edf9e64944065c732af6a4e1bb91ca2896df8a660d3ea14fcda9d'),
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
    d = pd.read_excel(raw('Banco_Dados_Projeto_FAPESP-1.xlsx'))
    assert len(d) == 148
    d["id"] = range(1, 149)
    d["cov_age"] = d["idade"]
    for table, p, n, top in [("guirardello_2022_pes", "pes_", 24, 4), ("guirardello_2022_job_satisfaction", "sat_trab", 5, 5), ("guirardello_2022_pcsafequest", "PCSafe_", 28, 7)]:
        items = [c for c in d.columns if str(c).startswith(p)]
        assert len(items) == n
        write(table, d, items, list(range(1, top + 1)), ["cov_age"])


if __name__ == "__main__":
    main()
