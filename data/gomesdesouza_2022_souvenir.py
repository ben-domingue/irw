#!/usr/bin/env python3
# Source: https://zenodo.org/records/6590171
# DOI: 10.5281/zenodo.6590171
# Gomes de Souza, A., de Queiroz Barbosa, J. W., & Freitas da Costa, M. (2022). Souvenir de Viagem: Significado, Motivação e Atributos Determinantes do Ato de Presentear para o Viajante Brasileiro [Data set]. Zenodo. https://doi.org/10.5281/zenodo.6590171
# Data: 17-11_Significado_e_Motivações_do_Ato_de_Presentear_para_o_Viajante_Brasileiro_respostas_.csv
# License: CC BY 4.0 (stated on the deposit)
# Codebook: none
# Brazilian travellers, 654 people. Survey on souvenirs as gifts: motivation (MOT1-MOT5), meaning (SIG1-SIG12) and attributes (ATR1-ATR8), resp 1-7 as in the file. The file has no person variables. Rows that repeat an earlier row on every answer (three or more different values) are left out.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "gomesdesouza_2022_souvenir")
FILES = {
    '17-11_Significado_e_Motivações_do_Ato_de_Presentear_para_o_Viajante_Brasileiro_respostas_.csv': ('https://zenodo.org/api/records/6590171/files/17-11_Significado%20e%20Motiva%C3%A7%C3%B5es%20do%20Ato%20de%20Presentear%20para%20o%20Viajante%20Brasileiro%20%20%20(respostas).csv/content',
        '002fef6cbf82b2d6b30d02819d6e2da7c3c32484f827ee03a9b798ad94799e49'),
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
    d = pd.read_csv(raw('17-11_Significado_e_Motivações_do_Ato_de_Presentear_para_o_Viajante_Brasileiro_respostas_.csv'), sep=";")
    d.columns = [c.replace("\ufeff", "").strip() for c in d.columns]
    assert d.shape == (654, 25)
    d["id"] = range(1, 655)
    rep = repeated(d, list(d.columns[:25]))
    print("rows repeating an earlier row on all answers:", int(rep.sum()))
    d = d[rep == 0].copy()
    for table, p, n in [("gomesdesouza_2022_souvenir_motive", "MOT", 5), ("gomesdesouza_2022_souvenir_meaning", "SIG", 12), ("gomesdesouza_2022_souvenir_attributes", "ATR", 8)]:
        write(table, d, [f"{p}{i}" for i in range(1, n + 1)], [1, 2, 3, 4, 5, 6, 7], [])


if __name__ == "__main__":
    main()
