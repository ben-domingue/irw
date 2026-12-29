#!/usr/bin/env python3
# Source: https://zenodo.org/records/10337413
# DOI: 10.5281/zenodo.10337413
# Gaspodini, I. (2023). Coleta de Dados de Pesquisa de Doutorado: Estresse de Minoria e Violência entre Parceiros Íntimos na População LGBTIQ+ [Data set]. Zenodo. https://doi.org/10.5281/zenodo.10337413
# Data: 2020-05-08_Banco_de_dados_original.xlsx
# License: CC BY 4.0 (stated on the deposit)
# Codebook: none
# Online survey for a doctoral thesis on minority stress and intimate partner violence among LGBTIQ+ people in Brazil, 474 people. Every question carries a running number in its heading (001-133) and the violence questions a number and letter (1a-43b); items use those numbers.
# resp is as recorded; the DASS-21 is stored 1-4 (the usual 0-3 plus one).
# Partner behaviour (Revised Conflict Tactics Scales, 1a-39b, and four further pairs 40a-43b on identity-related abuse): 0 never, 1 once, 2 twice, 3 3-5 times, 4 6-10 times, 5 11-20 times, 6 more than 20 times in the last year. "It happened, but not in the last year" is outside that order and is left out. a = the respondent did it, b = the partner did it. Questions 12b, 24a, 28b and 31a have no other answer than "never" once that category is gone and are left out.
# State of residence, religion named, relationship label and the time stamp are left out. Rows that repeat an earlier row on every answer (three or more different values) are left out.
# Item text: shipped for DASS-21 in the official English, which the Portuguese headings match item by item; not shipped for the others -- the headings hold the Portuguese wording of published instruments (CTS2, Brief COPE and minority stress scales) whose terms are not established; the wording is in the deposit's column headings.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "gaspodini_2023_lgbt")
FILES = {
    '2020-05-08_Banco_de_dados_original.xlsx': ('https://zenodo.org/api/records/10337413/files/2020-05-08%20Banco%20de%20dados%20original.xlsx/content',
        '36c56bfe5f9b289fb809a60e896a67a14cb4d998cd301cf0be39d43515544246'),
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
    d = pd.read_excel(raw('2020-05-08_Banco_de_dados_original.xlsx'))
    assert d.shape[0] == 474
    c = list(d.columns)
    d["id"] = range(1, 475)
    d["cov_age"] = pd.to_numeric(d[c[1]], errors="coerce")
    d["cov_trans"] = d[c[5]].map({"Sim": "yes", "Não": "no"})
    d["cov_sexual_orientation"] = d[c[6]]
    d["cov_relationship"] = d[c[129]]
    rep = repeated(d, c[12:129])
    print("rows repeating an earlier row on all answers:", int(rep.sum()))
    d = d[rep == 0].copy()
    covs = ["cov_age", "cov_trans", "cov_sexual_orientation", "cov_relationship"]
    num = lambda i: c[i].split(")")[0].strip()
    for table, a, b, first, last, p, top in [
            ('gaspodini_2023_minority_stress', 12, 60, '013', '061', 'ms', 5),
            ('gaspodini_2023_homonegativity', 62, 68, '063', '069', 'ih', 7),
            ('gaspodini_2023_outness', 69, 72, '070', '073', 'out', 5),
            ('gaspodini_2023_victimization', 73, 79, '074', '080', 'vic', 4),
            ('gaspodini_2023_brief_cope', 80, 107, '081', '108', 'cope', 4),
            ('gaspodini_2023_dass21', 108, 128, '109', '129', 'dass', 4),
    ]:
        assert num(a) == first and num(b) == last
        write(table, d, {c[i]: p + num(i) for i in range(a, b + 1)}, list(range(1, top + 1)), covs)
    lab = {"Nunca aconteceu": 0, "1 vez no último ano": 1, "2 vezes no último ano": 2, "3 a 5 vezes no último ano": 3, "6 a 10 vezes no último ano": 4, "11 a 20 vezes no último ano": 5, "+ de 20 vezes no último ano": 6}
    drop = {"12b", "24a", "28b", "31a"}
    for table, a, b, first, last in [("gaspodini_2023_cts2", 133, 210, "1a", "39b"), ("gaspodini_2023_identity_abuse", 211, 218, "40a", "43b")]:
        assert num(a) == first and num(b) == last
        q = [i for i in range(a, b + 1) if num(i) not in drop]
        seen = set(d[[c[i] for i in q]].stack().dropna())
        assert all(v in lab or v.startswith("Aconteceu antes") for v in seen), seen
        x = d.copy()
        for i in q:
            x[c[i]] = x[c[i]].map(lab)
        write(table, x, {c[i]: "p" + num(i) for i in q}, list(range(7)), covs)


if __name__ == "__main__":
    main()
