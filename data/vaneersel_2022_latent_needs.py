#!/usr/bin/env python3
# Source: https://doi.org/10.34894/3O5HNB
# DOI: 10.34894/3O5HNB
# van Eersel, J., Taris, T., & Boelen, P. (2022). Symptoms of complicated grief and depression following job loss: Can engagement in non-work activities bring relief? [Data set]. DataverseNL. https://doi.org/10.34894/3O5HNB
# Data: Diary_study_Jahoda.sav
# License: CC BY 4.0 (CC BY 4.0 on the DataverseNL record)
# Codebook: Diary_study_Jahoda_codebook.csv
# Dutch adults who had lost their job, 238 people who kept a diary for up to five days. Five needs that work usually meets (purpose, contact, status, time structure, activity), 1-5.
# wave is the position of the entry among the person's entries in the file.
# Item text: not shipped; the variable labels name the need and not the question.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "vaneersel_2022_latent_needs")
FILES = {
    "Diary_study_Jahoda.sav": ("https://dataverse.nl/api/access/datafile/314536?format=original",
        "270e33ff338032ebc85e68611337befaddf3a04a2fe928130379b80ae14fcf0a"),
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


def write(table, wide, items, allowed, covs, undo=(), top=None, floor=100):
    """Melt `items` ({source column: item code}) and write one IRW table.

    `undo` lists item codes the deposit had reverse-coded; they are returned to the answer given (top - x).
    """
    items = items if isinstance(items, dict) else {c: c for c in items}
    x = wide[list(items) + covs].rename(columns=items).copy()
    x.insert(0, "id", wide["id"])
    long = x.melt(id_vars=["id"] + covs, value_vars=list(dict.fromkeys(items.values())), var_name="item", value_name="resp")
    long["resp"] = pd.to_numeric(long["resp"], errors="coerce")
    long = long.dropna(subset=["resp"])
    bad = ~long["resp"].isin(allowed)
    if bad.any():
        print(table, "dropped", int(bad.sum()), "cells outside the scale:", sorted(long.loc[bad, "resp"].unique())[:8])
    long = long[~bad]
    long["resp"] = long["resp"].astype(int)
    if undo:
        assert set(undo) <= set(long["item"])
        long["resp"] = long["resp"].where(~long["item"].isin(undo), top - long["resp"])
    key = ["id", "item"] + (["wave"] if "wave" in covs else [])
    long = long[["id", "item", "resp"] + covs].sort_values(key)
    assert not long.duplicated(key).any()
    assert long["id"].nunique() >= floor and long["item"].nunique() == len(set(items.values()))
    fails = [c for c in run_qc(long, permitted_values=allowed) if c.status == "fail"]
    assert not fails, fails
    os.makedirs(OUT, exist_ok=True)
    long.to_csv(os.path.join(OUT, table + ".csv"), index=False)
    print(f"{table}: {long['id'].nunique()} ids, {long['item'].nunique()} items, {len(long)} rows")


def main():
    d = pd.read_spss(raw("Diary_study_Jahoda.sav"), convert_categoricals=False)
    assert len(d) == 1055 and d["ID"].nunique() == 238
    d["id"] = d["ID"].astype(int)
    d["wave"] = d.groupby("id").cumcount() + 1
    d["cov_gender"], d["cov_age"], d["cov_education"], d["cov_year"], d["cov_weekday"] = d["Gender"], d["Age"], d["Education"], d["Year"], d["weekday"]
    write("vaneersel_2022_latent_needs", d, [f"Lat{i}" for i in range(1, 6)], [1, 2, 3, 4, 5], ["wave", "cov_gender", "cov_age", "cov_education", "cov_year", "cov_weekday"])


if __name__ == "__main__":
    main()
