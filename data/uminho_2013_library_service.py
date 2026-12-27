#!/usr/bin/env python3
# Source: https://doi.org/10.34622/DATAREPOSITORIUM/2T9AQP
# DOI: 10.34622/DATAREPOSITORIUM/2T9AQP
# Serviços de Documentação e Bibliotecas, Universidade do Minho (2019-2026). Avaliação da qualidade do atendimento aos utilizadores das bibliotecas da Universidade do Minho, 2013-2016, 2020 and 2021 [Data sets]. Repositório de Dados da Universidade do Minho. https://doi.org/10.34622/DATAREPOSITORIUM/2T9AQP, 10.34622/DATAREPOSITORIUM/KFNB2M, 10.34622/DATAREPOSITORIUM/SMN7YS, 10.34622/DATAREPOSITORIUM/49XR97, 10.34622/DATAREPOSITORIUM/PJZSFQ, 10.34622/DATAREPOSITORIUM/B3RAFB
# Data: 34_Dados2013.xlsx, 62_Dados2014.xlsx, 64_Dados2015.xlsx, 68_Dados_2016_RI.xlsx, 2208_01_qualidade-atendimento-dados-2020.xlsx, 8110_01_qualidade-atendimento-dados-2021.xlsx
# License: CC BY 4.0 (stated on the deposit)
# Codebook: none
# Users of the University of Minho libraries, Portugal. The same short questionnaire on service quality in six years, one table with cov_year: seven ratings 1-10 (overall quality of the service, then friendliness, politeness, clarity, efficiency, speed and availability of the staff). ids are year * 10000 + row; nothing links a person across years.
# The 2013 file is also stored, byte for byte the same table, under another record of the series (SFJQHF). The final overall judgement in words, the comments and the library are left out.
# 2013-2016 are CC0; 2020 and 2021 are CC BY 4.0, and the 2013 record names CC BY 4.0 too, so the table carries CC BY 4.0.
# Item text: shipped (column headings of the 2015-2021 files).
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "uminho_2013_library_service")
FILES = {
    '34_Dados2013.xlsx': ('https://datarepositorium.uminho.pt/api/access/datafile/34?format=original',
        '686e74e00efdd382281df6b76f6387b9dcb1478f57d17fa4f4355a22d2b4ea7c'),
    '62_Dados2014.xlsx': ('https://datarepositorium.uminho.pt/api/access/datafile/62?format=original',
        '038d1443654ec93cbdfc10c0d6dcf7e2d1a907b8466a2a833d76e88b688bdd93'),
    '64_Dados2015.xlsx': ('https://datarepositorium.uminho.pt/api/access/datafile/64?format=original',
        '21ba33180850b9106c79ff8c6c7fa020b7c164cfec9c18bdd23da4cfdbe30fb4'),
    '68_Dados_2016_RI.xlsx': ('https://datarepositorium.uminho.pt/api/access/datafile/68?format=original',
        '55e7b202e648513c37be3a92079dcf7894dd75403c412c03e9255aa524958701'),
    '2208_01_qualidade-atendimento-dados-2020.xlsx': ('https://datarepositorium.uminho.pt/api/access/datafile/2208',
        '65618d573454ddedb81fe82c47f3d12e0d4ca9957336f47d5c4626b2a1702b04'),
    '8110_01_qualidade-atendimento-dados-2021.xlsx': ('https://datarepositorium.uminho.pt/api/access/datafile/8110',
        'ee401cdf5ab9454f515b0cf6b4623685978cfc73de75150ad035eae63720c0ae'),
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
    parts = []
    for year, name, sheet, skip, at in [(2013, '34_Dados2013.xlsx', "Dados", 2, 5), (2014, '62_Dados2014.xlsx', "Dados", 1, 5), (2015, '64_Dados2015.xlsx', "Dados", 1, 3), (2016, '68_Dados_2016_RI.xlsx', "Dados", 1, 3),
                                        (2020, '2208_01_qualidade-atendimento-dados-2020.xlsx', "Sheet1", 1, 3), (2021, '8110_01_qualidade-atendimento-dados-2021.xlsx', "DADOS GERAIS 2021", 1, 4)]:
        x = pd.read_excel(raw(name), sheet_name=sheet, header=None, usecols=range(13 if year in (2013, 2014, 2021, 2020) else 12))
        head = [str(v) for v in (x.iloc[0] if year != 2013 else x.iloc[1])]
        want = ["Simp", "Educ", "Clar", "Efic", "Rap", "Disp"]
        assert all(w.lower() in head[at + 1 + k].lower() for k, w in enumerate(want)), (year, head)
        age = [str(v) for v in x.iloc[0]].index("Idade")
        x = x.iloc[skip:]
        y = x.iloc[:, at:at + 7].set_axis([f"q{k}" for k in range(1, 8)], axis=1)
        y["cov_age"] = pd.to_numeric(x.iloc[:, age], errors="coerce")
        y["cov_year"] = year
        y["id"] = [year * 10000 + k for k in range(1, len(y) + 1)]
        y = y[y[[f"q{k}" for k in range(1, 8)]].notna().any(axis=1)]
        print(year, len(y))
        y["cov_age"] = y["cov_age"].where(y["cov_age"].between(10, 100))
        parts.append(y)
    write("uminho_2013_library_service", pd.concat(parts, ignore_index=True), [f"q{k}" for k in range(1, 8)], list(range(1, 11)), ["cov_year", "cov_age"])


if __name__ == "__main__":
    main()
