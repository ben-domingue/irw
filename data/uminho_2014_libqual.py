#!/usr/bin/env python3
# Source: https://doi.org/10.34622/DATAREPOSITORIUM/UQVH0Q
# DOI: 10.34622/DATAREPOSITORIUM/UQVH0Q
# Serviços de Documentação e Bibliotecas, Universidade do Minho (2019-2022). A aplicação do LibQual aos utilizadores das bibliotecas da Universidade do Minho, 2014-2019 [Data sets]. Repositório de Dados da Universidade do Minho. https://doi.org/10.34622/DATAREPOSITORIUM/UQVH0Q, 10.34622/DATAREPOSITORIUM/POUMKS, 10.34622/DATAREPOSITORIUM/15BMZS, 10.34622/DATAREPOSITORIUM/TSMIXI, 10.34622/DATAREPOSITORIUM/ZXJGNT, 10.34622/DATAREPOSITORIUM/QLXEWJ
# Data: 37_LibQualDados2014.xlsx, 49_LibQualDados2015.xlsx, 50_LibQualDados2016.xlsx, 54_LibQualDados2017.xlsx, 397_LibQualDados2018.xlsx, 398_LibQualDados2019.xlsx
# License: CC BY 4.0 (stated on the deposit)
# Codebook: none
# Users of the University of Minho libraries, Portugal. LibQUAL questionnaire, 22 items (A1-A9 affect of service, E1-E5 library as place, C1-C8 information control), 1-9, in six years, one table with cov_year. ids are year * 10000 + row; nothing links a person across years.
# The 2014 and 2015 questionnaires asked for the minimum, observed and desired level of each item; the observed level is used, because the later years asked for one rating. Rows with no rating and the comments are left out.
# 2014-2016, 2018 and 2019 are CC0; 2017 is CC BY 4.0, so the table carries CC BY 4.0.
# Item text: not shipped -- the headings hold the Portuguese LibQUAL+ items, an instrument of the Association of Research Libraries.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "uminho_2014_libqual")
FILES = {
    '37_LibQualDados2014.xlsx': ('https://datarepositorium.uminho.pt/api/access/datafile/37?format=original',
        '63e9f07a51dc9443fcf3a882608c48973e2ad60f9fbca504013bfe081ede401b'),
    '49_LibQualDados2015.xlsx': ('https://datarepositorium.uminho.pt/api/access/datafile/49?format=original',
        '985da83f78f20bcb577e35ad7e2e73c3625b91bb2d247733880674bed076d128'),
    '50_LibQualDados2016.xlsx': ('https://datarepositorium.uminho.pt/api/access/datafile/50?format=original',
        '23f69f14172ca0d18e0997c364bf3d34ec9eccd1525d7f1066ff43853a71b889'),
    '54_LibQualDados2017.xlsx': ('https://datarepositorium.uminho.pt/api/access/datafile/54?format=original',
        '803bdaaf738b73df6eaafc4e856382f63091583cd44c43e67ccd596f41475809'),
    '397_LibQualDados2018.xlsx': ('https://datarepositorium.uminho.pt/api/access/datafile/397?format=original',
        '81b23c6e274f4c01bfc9896d6a7384c71dbe56c81d627c68ba8bd968444a5719'),
    '398_LibQualDados2019.xlsx': ('https://datarepositorium.uminho.pt/api/access/datafile/398?format=original',
        'c207a73b1e5735ad13579fc297a0226a438eed235ca85024c0306cb67a360952'),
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
    items = [f"A{i}" for i in range(1, 10)] + [f"E{i}" for i in range(1, 6)] + [f"C{i}" for i in range(1, 9)]
    parts = []
    for year, name in [(2014, '37_LibQualDados2014.xlsx'), (2015, '49_LibQualDados2015.xlsx'), (2016, '50_LibQualDados2016.xlsx'), (2017, '54_LibQualDados2017.xlsx'), (2018, '397_LibQualDados2018.xlsx'), (2019, '398_LibQualDados2019.xlsx')]:
        x = pd.read_excel(raw(name), sheet_name="Dados " if year == 2015 else "Dados")
        head = [" ".join(str(c).split()) for c in x.columns]
        if year == 2014:
            at = [i for i, h in enumerate(head) if "Valor obs" in h]
            assert [head[i].split()[0] for i in at] == items
        elif year == 2015:
            first = [min(i for i, h in enumerate(head) if h.split()[0] == q) for q in items]
            assert first == list(range(3, 3 + 66, 3))
            at = [i + 1 for i in first]
        else:
            a = min(i for i, h in enumerate(head) if h.startswith("Valor afetivo"))
            at = list(range(a, a + 22))
            assert head[a + 9].startswith("A biblioteca") and head[a + 14].startswith("Controlo") and head[a + 22].startswith("Observa")
        y = x.iloc[:, at].set_axis(items, axis=1).apply(pd.to_numeric, errors="coerce")
        y["cov_year"] = year
        y["id"] = [year * 10000 + k for k in range(1, len(y) + 1)]
        y = y[y[items].notna().any(axis=1)]
        print(year, len(y))
        parts.append(y)
    write("uminho_2014_libqual", pd.concat(parts, ignore_index=True), items, list(range(1, 10)), ["cov_year"])


if __name__ == "__main__":
    main()
