#!/usr/bin/env python3
# Source: https://zenodo.org/records/10656152
# DOI: 10.5281/zenodo.10656152
# Paper: Hauck & Laskoski (2024), Zenodo dataset for the Brazilian Portuguese validation of the Epistemic Trust, Mistrust and Credulity Questionnaire.
# Data: ETMCQ.xlsx
# License: CC BY 4.0
# Codebook: none
# Brazilian immigrants in Germany, 487 people. ETMCQ (15 items, 1 "discordo totalmente" to 7
# "concordo totalmente"), CORE-10 (0 "nunca" to 4 "quase sempre ou sempre") and a 20-item Big Five
# inventory (1-5). The file holds the answer words; the numbers are assigned here in that order,
# and no item is reversed.
# Income and skin colour are not carried.
# Item text: not shipped -- the deposit has item numbers only.
# PII: no names, contact details, dates or locations in the file.
# id is the row position in the source file; resp is as recorded unless stated above.

import hashlib
import os
import sys
import urllib.request

import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from irw_validate._checks import run_qc  # noqa: E402

OUT = os.path.join(ROOT, "automated_finding", "irw_output")
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "hauck_2024_etmcq")
FILES = {
    "ETMCQ.xlsx": ("https://zenodo.org/api/records/10656152/files/Alemanha%20banco%20ETMCQ%20.xlsx/content",
        "c8aff445b86412b4f249db745c1568c4af2957fd0ff60b60fb02a48bff209d43"),
}


def raw(name):
    """Download once, check the sha256, return the local path."""
    url, sha = FILES[name]
    os.makedirs(CACHE, exist_ok=True)
    path = os.path.join(CACHE, name)
    if not os.path.exists(path):
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (research data)"})
        with urllib.request.urlopen(req, timeout=300) as r, open(path, "wb") as fh:
            fh.write(r.read())
    with open(path, "rb") as fh:
        assert hashlib.sha256(fh.read()).hexdigest() == sha, name + " changed at the source"
    return path


def write(table, wide, items, allowed, covs):
    """Melt `items` ({source column: item code}) and write one IRW table."""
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
    long = long[["id", "item", "resp"] + covs].sort_values(["id", "item"])
    assert not long.duplicated(["id", "item"] + (["wave"] if "wave" in covs else [])).any()
    assert long["id"].nunique() >= 100 and long["item"].nunique() == len(items)
    fails = [c for c in run_qc(long, permitted_values=allowed) if c.status == "fail"]
    assert not fails, fails
    os.makedirs(OUT, exist_ok=True)
    long.to_csv(os.path.join(OUT, table + ".csv"), index=False)
    print(f"{table}: {long['id'].nunique()} ids, {long['item'].nunique()} items, {len(long)} rows")


def main():
    d = pd.read_excel(raw("ETMCQ.xlsx"))
    assert d.shape == (487, 50), d.shape
    d["id"] = range(1, len(d) + 1)
    d["cov_age"] = d["Idade"].where(d["Idade"] >= 18)                 # one recorded age of 9
    d["cov_gender"] = d["Sexo"].map({"Feminino": "female", "Masculino": "male"})
    d["cov_education"] = d["Escolaridade:"]
    agree7 = ["Discordo totalmente", "Discordo", "Discordo parcialmente", "Nem concordo nem discordo", "Concordo parcialmente", "Concordo", "Concordo totalmente"]
    freq5 = ["Nunca", "Raramente", "Às vezes", "Muitas vezes", "Quase sempre ou sempre"]
    agree5 = ["Discordo totalmente", "Discordo em parte", "Nem concordo nem discordo", "Concordo em parte", "Concordo totalmente"]
    for table, p, n, words, first in [("etmcq", "Epis", 15, agree7, 1), ("core10", "Core", 10, freq5, 0), ("bfi20", "BFI", 20, agree5, 1)]:
        cols = [f"{p}_{i}" for i in range(1, n + 1)]
        key = {w: k for k, w in enumerate(words, first)}
        assert set(d[cols].stack().dropna()) == set(words)
        d[cols] = d[cols].apply(lambda s: s.map(key))
        write("hauck_2024_" + table, d, {c: c for c in cols}, list(key.values()), ["cov_age", "cov_gender", "cov_education"])


if __name__ == "__main__":
    main()
