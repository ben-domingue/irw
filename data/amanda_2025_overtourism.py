#!/usr/bin/env python3
# Source: https://doi.org/10.6084/m9.figshare.29604929.v2
# DOI: 10.6084/m9.figshare.29604929.v2
# Amanda, P. (2025). Data Questionnaire & Output SPSS (Domestic & International Tourists) [Data set]. figshare. https://doi.org/10.6084/m9.figshare.29604929.v2
# Data: Data_Questionnaire_Domestic_International_Tourists_.xlsx
# License: CC BY 4.0 (CC BY 4.0 on the DataCite record)
# Codebook: none
# Tourists who visited Canggu, Bali, in 2023-2024: 109 Indonesian and 101 international, told apart by cov_study.
# overtourism: 10 statements, 1-5. tourist_experience: 12 statements, 1-5. Codes O1-10 and E1-12 are the order in the file, whose column headings are the statements.
# International ids start at 1001. Home region, income and spending are left out.
# Item text: shipped (column headings).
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "amanda_2025_overtourism")
FILES = {
    'Data_Questionnaire_Domestic_International_Tourists_.xlsx': ('https://ndownloader.figshare.com/files/56871488',
        '6df404c02a22dd357ff681041151232d6f0256fd93174173548948fc3da0a376'),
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
    for k, (sheet, name) in enumerate((("Domestic Tourist", "domestic"), ("International Tourist", "international"))):
        x = pd.read_excel(raw('Data_Questionnaire_Domestic_International_Tourists_.xlsx'), sheet_name=sheet)
        x.columns = [c.strip() for c in x.columns]
        x["id"] = k * 1000 + 1 + pd.RangeIndex(len(x))
        x["cov_study"] = name
        parts.append(x)
    heads = list(parts[0].columns[10:32])
    assert heads == list(parts[1].columns[10:32])
    assert heads[0].startswith("I feel crowded") and heads[10].startswith("I feel dissatisfied") and heads[21].startswith("I find the landscape")
    d = pd.concat(parts, ignore_index=True)
    assert len(d) == 210
    d["cov_gender"] = d["Gender"].str.strip().str.lower()
    write("amanda_2025_overtourism", d, {h: f"O{i}" for i, h in enumerate(heads[:10], 1)}, [1, 2, 3, 4, 5], ["cov_study", "cov_gender"])
    write("amanda_2025_tourist_experience", d, {h: f"E{i}" for i, h in enumerate(heads[10:], 1)}, [1, 2, 3, 4, 5], ["cov_study", "cov_gender"])


if __name__ == "__main__":
    main()
