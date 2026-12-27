#!/usr/bin/env python3
# Source: https://doi.org/10.25824/redu/RONEFN
# DOI: 10.25824/redu/RONEFN
# Zezzo, L. V., & Coltri, P. P. (2025). Respostas sobre educação ambiental e mudanças climáticas [Data set]. Repositório de Dados de Pesquisa da Unicamp. https://doi.org/10.25824/redu/RONEFN
# Data: Educação_Ambiental_e_Mudanças_Climáticas_respostas_.xls
# License: CC BY-NC 4.0 (stated on the deposit)
# Codebook: none
# Online survey on climate change, mostly people in Brazil, 1,115 rows of which 1,113 agreed to take part, 2021. Two question blocks:
# concern about climate change (4 items): 1 Nem um pouco preocupado, 2 Não muito preocupado, 3 Um pouco preocupado, 4 Muito preocupado;
# beliefs about climate change (6 items): 1 Definitivamente não (é verdade), 2 Provavelmente não (é verdade), 3 Provavelmente sim / verdade, 4 Definitivamente sim / verdade; "Não sei" is left out.
# Items are the block prefix and the position. Nationality, country, profession and single questions are left out.
# Item text: not shipped -- the headings hold Portuguese versions of International Social Survey Programme environment items and similar survey questions, terms not established.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "zezzo_2025_climate")
FILES = {
    'Educação_Ambiental_e_Mudanças_Climáticas_respostas_.xls': ('https://redu.unicamp.br/api/access/datafile/14638',
        '8c10517315679d4d0693e7718a84fec692cc5219518e607473e05bc60f500189'),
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
    d = pd.read_excel(raw('Educação_Ambiental_e_Mudanças_Climáticas_respostas_.xls'))
    assert len(d) == 1115
    head = [" ".join(str(c).split()) for c in d.columns]
    cols = list(d.columns)
    d["id"] = range(1, 1116)
    d = d[d[cols[1]].str.startswith("Concordo")].copy()
    assert len(d) == 1113
    d["cov_age"] = pd.to_numeric(d[cols[2]], errors="coerce")
    d["cov_gender"] = d[cols[6]].map({"Feminino": "female", "Masculino": "male"})
    covs = ["cov_age", "cov_gender"]
    worry = {"Nem um pouco preocupado": 1, "Não muito preocupado": 2, "Um pouco preocupado": 3, "Muito preocupado": 4}
    true = {"Definitivamente não é verdade": 1, "Provavelmente não é verdade": 2, "Provavelmente verdade": 3, "Definitivamente verdade": 4,
            "Definitivamente não": 1, "Provavelmente não": 2, "Provavelmente sim": 3, "Definitivamente sim": 4}
    assert head[24].startswith("Quão preocupado") and head[17].startswith("Para cada afirmação") and head[22].startswith("Para cada afirmação")
    for a, b, lab, ok in [(24, 27, worry, set()), (17, 22, true, {"Não sei"})]:
        for i in range(a, b + 1):
            assert set(d[cols[i]].dropna()) - set(lab) <= ok, set(d[cols[i]].dropna()) - set(lab)
            d[cols[i]] = d[cols[i]].map(lab)
    write("zezzo_2025_climate_concern", d, {cols[i]: f"concern{i - 23}" for i in range(24, 28)}, [1, 2, 3, 4], covs)
    write("zezzo_2025_climate_beliefs", d, {cols[i]: f"belief{i - 16}" for i in range(17, 23)}, [1, 2, 3, 4], covs)


if __name__ == "__main__":
    main()
