#!/usr/bin/env python3
# Source: https://doi.org/10.25824/redu/FNVRKP
# DOI: 10.25824/redu/FNVRKP
# Setta, A. V. A., & Lucca, S. R. (2025). Digital estressors scale: tradução, adaptação transcultural e validade de pequena escala [Data set]. Repositório de Dados de Pesquisa da Unicamp. https://doi.org/10.25824/redu/FNVRKP
# Data: Estudo_piloto-respostas_anonimizado_.xlsx
# License: CC BY-NC 4.0 (stated on the deposit)
# Codebook: none
# Working adults in Brazil, 139 people. Brazilian Portuguese version of the Digital Stressors Scale (Fischer, Reuter and Riedl 2021), 50 items in ten groups of five, 1 Discordo totalmente to 7 Concordo totalmente; "-1" (does not know) is left out.
# Items are dss1-dss50 in file order; the headings number the items 1-5 inside each group.
# Region and free comments are left out.
# Item text: not shipped -- the headings hold a translation of a published scale whose terms are not established.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "setta_2025_digital_stressors")
FILES = {
    'Estudo_piloto-respostas_anonimizado_.xlsx': ('https://redu.unicamp.br/api/access/datafile/15961',
        '0e13293e077901dbe2777f2342fc6ba9a2e53c4b689ffeeab3324818fcb7a758'),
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
    d = pd.read_excel(raw('Estudo_piloto-respostas_anonimizado_.xlsx'))
    assert len(d) == 139
    head = [" ".join(str(c).split()) for c in d.columns]
    cols = list(d.columns)
    d["id"] = range(1, 140)
    d["cov_gender"] = d["Qual seu gênero"].map({"Feminino": "female", "Masculino": "male"})
    assert all(head[9 + k].startswith(f"{k % 5 + 1}.") for k in range(50))
    for i in range(9, 59):
        d[cols[i]] = pd.to_numeric(d[cols[i]].astype(str).str.extract(r"^(-?\d)")[0])
    write("setta_2025_digital_stressors", d.replace(-1, None), {cols[9 + k]: f"dss{k + 1}" for k in range(50)}, [1, 2, 3, 4, 5, 6, 7], ["cov_gender"])


if __name__ == "__main__":
    main()
