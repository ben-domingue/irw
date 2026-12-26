#!/usr/bin/env python3
# Source: https://zenodo.org/records/14834850
# DOI: 10.5281/zenodo.14834850
# Dantas, M. do S. M., Cavalcanti, E. A. H., Fragoso, L. S. de M., Lima Filho, A. P., Cabral Junior, C. R., & Bandeira, J. M. M. D. (2025). Analysis of aging and quality of life in riverside communities of Lower São Francisco (2022-2023) [Data set]. Zenodo. https://doi.org/10.5281/zenodo.14834850
# Data: banco_ESF_2022_2023.xlsx
# License: CC BY 4.0 (stated on the deposit)
# Codebook: https://zenodo.org/api/records/14834850/files/READ.ME.txt/content
# Older people in riverside communities of the lower São Francisco river, Brazil, 172 people, surveyed in 2022 or 2023. Quality of life, 8 items, 1-5.
# The letters in the item codes are the domains (DF physical, PS and PSI psychological, RS social, MA environment).
# Place and municipality are left out.
# Item text: not shipped -- item numbers only; no questionnaire in the deposit.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "dantas_2025_quality_of_life")
FILES = {
    'banco_ESF_2022_2023.xlsx': ('https://zenodo.org/api/records/14834850/files/banco_ESF_2022_2023.xlsx/content',
        'f305f6347855f24b6bba4fe1f67ac32772085dbd0ada7fa5fb92f2f700aa4fb4'),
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
    d = pd.read_excel(raw("banco_ESF_2022_2023.xlsx"))
    assert len(d) == 172
    d["id"] = range(1, 173)
    d["cov_age"] = d["IDADE"]
    d["cov_gender"] = d["SEXO"].str.strip().str[0].map({"F": "female", "M": "male"})
    d["cov_survey_year"] = d["ANO"].map({1: 2022, 2: 2023})
    write("dantas_2025_quality_of_life", d, [c for c in d.columns if c.startswith("P_")], [1, 2, 3, 4, 5],
          ["cov_gender", "cov_age", "cov_survey_year"])


if __name__ == "__main__":
    main()
