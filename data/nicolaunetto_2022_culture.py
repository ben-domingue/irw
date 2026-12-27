#!/usr/bin/env python3
# Source: https://doi.org/10.25824/redu/70XUNS
# DOI: 10.25824/redu/70XUNS
# Nicolau Netto, M., Bertoncelo, E. R. E., & Castro, A. L. (2022). Práticas culturais na pandemia [Data set]. Repositório de Dados de Pesquisa da Unicamp. https://doi.org/10.25824/redu/70XUNS
# Data: Banco_dados_C_0_.xlsx
# License: CC BY-NC 4.0 (stated on the deposit)
# Codebook: none
# Students, researchers, teachers and staff of Brazilian universities, 5,165 people, August 2020 onward. Liking of 18 film genres and 20 music genres (1 "odeio" to 5 "adoro"; "Não conheço" is outside the scale and left out) and interest in 20 activities before the quarantine (1-5).
# Items are the block prefix and the position of the row in the file (the activity block is split over three places, columns 131-138, 436-441 and 461-466).
# Rows that repeat an earlier row on every one of these answers are left out. Not used: change in the frequency of activities (its answers are not ordered), household questions and all free text.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "nicolaunetto_2022_culture")
FILES = {
    'Banco_dados_C_0_.xlsx': ('https://redu.unicamp.br/api/access/datafile/3722',
        'df5d393bb7ac04360097b59598215c1c4a22222fe29608ca73966ed0f0f1ea60'),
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
    d = pd.read_excel(raw('Banco_dados_C_0_.xlsx'))
    assert len(d) == 5165
    head = [" ".join(str(c).split()) for c in d.columns]
    cols = list(d.columns)
    d["id"] = range(1, 5166)
    d["cov_age"] = pd.to_numeric(d["Idade"], errors="coerce")
    d["cov_role"] = d["cargo_funcao"]
    rep = repeated(d, [cols[i] for i in list(range(92, 130)) + list(range(131, 139)) + list(range(436, 442)) + list(range(461, 467))])
    print("rows repeating an earlier row on all answers:", int(rep.sum()))
    d = d[rep == 0].copy()
    for table, at, p, word in [("nicolaunetto_2022_film_tastes", list(range(92, 110)), "film", "tipos de filmes"), ("nicolaunetto_2022_music_tastes", list(range(110, 130)), "mus", "tipos de música"),
                               ("nicolaunetto_2022_activity_interest", list(range(131, 139)) + list(range(436, 442)) + list(range(461, 467)), "act", "grau de interesse")]:
        assert all(word in head[i] and head[i].endswith("]") for i in at) and sum(word in h for h in head) == len(at)
        x = d.copy()
        x[[cols[i] for i in at]] = x[[cols[i] for i in at]].replace("Não conheço", None)
        write(table, x, {cols[i]: f"{p}{k}" for k, i in enumerate(at, 1)}, [1, 2, 3, 4, 5], ["cov_age", "cov_role"])


if __name__ == "__main__":
    main()
