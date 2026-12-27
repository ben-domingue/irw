#!/usr/bin/env python3
# Source: https://zenodo.org/records/14601030
# DOI: 10.5281/zenodo.14601030
# Charzyńska, E., Atroszko, P. A., Buźniak, A., Czerwiński, S. K., Schneider, Z., & Woropay-Hordziejewicz, N. (2025). Perceived Coworkers' Work Addiction: Scale Development and Validation [Data set]. Zenodo. https://doi.org/10.5281/zenodo.14601030
# Data: Data.csv
# License: CC BY 4.0 (stated on the deposit)
# Codebook: Codebook.csv of the deposit
# Perceived Coworkers' Work Addiction Scale, 33,222 employees from 85 cultures. The supervisor items ask for agreement (1-7), the colleague items for how many colleagues (1 nobody to 7 all), so they are two tables. The five IWAS items of the file are not built: the same project's charzynska_2026_iwas5 has them (10.5281/zenodo.24139252). Job stress and job satisfaction are single items.
# Item text: shipped (Codebook.csv gives the wording for each column name)
# PII: none in the file. The deposit's ID is a running number.
# id is the row position in the source file unless stated above; resp is as recorded unless stated above.

import hashlib
import os
import re
import sys
import urllib.request

import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from irw_validate._checks import run_qc  # noqa: E402

OUT = os.path.join(ROOT, "automated_finding", "irw_output")
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "charzynska_2025_pcwas")
FILES = {
    'Data.csv': ('https://zenodo.org/api/records/14601030/files/Data.csv/content',
        '7ef190a4d4674a59d5fa4518e558bc1cc68381c18a1bd2cf26cabb6de5b5dbdb'),
    'Codebook.csv': ('https://zenodo.org/api/records/14601030/files/Codebook.csv/content',
        '304a0eb365af1e8b2ee6cd248eed2654ba45c08d9acd287e713370e47ad6c6fb'),
}


def raw(name):
    """Download once, check the sha256, return the local path."""
    url, sha = FILES[name]
    os.makedirs(CACHE, exist_ok=True)
    path = os.path.join(CACHE, name)
    if not os.path.exists(path):
        req = urllib.request.Request(url, headers={"User-Agent": "irw-pipeline/1.0"})
        with urllib.request.urlopen(req, timeout=1200) as r:
            body = r.read()
        assert hashlib.sha256(body).hexdigest() == sha, name + " changed at the source"
        with open(path, "wb") as fh:
            fh.write(body)
    with open(path, "rb") as fh:
        assert hashlib.sha256(fh.read()).hexdigest() == sha, name + " changed at the source"
    return path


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
    d = pd.read_csv(raw("Data.csv"), sep=None, engine="python", encoding="utf-8-sig")
    assert len(d) == 33222 and d["ID"].is_unique
    d["id"] = range(1, len(d) + 1)
    k = pd.read_csv(raw("Codebook.csv"), sep=";", encoding="utf-8-sig").set_index("Variable")["Values (response categories)"]
    names = dict(p.strip().split(" = ", 1) for p in k["Culture"].split(", ") if " = " in p)
    d["cov_culture"] = d["Culture"].map({int(a): re.sub(r" \([A-Za-z]+\)$", "", b) for a, b in names.items()})
    assert d["cov_culture"].notna().all() and d["cov_culture"].nunique() == 85
    d["cov_gender"] = d["Gender"].map({0: "female", 1: "male"})
    d["cov_manager"] = d["Manager"]
    covs = ["cov_culture", "cov_gender", "cov_manager"]
    write("charzynska_2025_pcwas_supervisor", d, ["PWAS1", "PWAS2", "PWAS3"], list(range(1, 8)), covs)
    write("charzynska_2025_pcwas_colleagues", d, ["PWAC1", "PWAC2", "PWAC3"], list(range(1, 8)), covs)


if __name__ == "__main__":
    main()
