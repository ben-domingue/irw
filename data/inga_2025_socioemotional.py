#!/usr/bin/env python3
# Source: https://zenodo.org/records/17268374
# DOI: 10.5281/zenodo.17268374
# Inga (2025). Base de datos habilidades socioemocionales y resiliencia [Data set]. Zenodo. https://doi.org/10.5281/zenodo.17268374
# Data: data.xlsx
# License: CC BY 4.0 (stated on the deposit)
# Codebook: none
# 110 pupils aged 14 and 15 in Lima. The columns of the resilience scale stand under its five facets and carry the item number; items are coded rs and that number. zenodo 17268496 is a copy of this deposit.
# Item text: not shipped -- the file has item numbers only
# PII: none in the file.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "inga_2025_socioemotional")
FILES = {
    'data.xlsx': ('https://zenodo.org/api/records/17268374/files/BASE%20DE%20DATOS_MPE_2025.xlsx/content',
        '2733515bf832de817da250b1c7da13c3c1c6402e30b572d664e3d11a4a62901e'),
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
    d = pd.read_excel(raw("data.xlsx"), header=1)
    d = d[pd.to_numeric(d.iloc[:, 0], errors="coerce").notna()].reset_index(drop=True)
    assert len(d) == 110
    d["id"] = range(1, 111)
    skills = {f"it{i}": f"it{i}" for i in range(1, 28)}
    cols = [c for c in d.columns[34:60] if str(c).startswith("it")]
    rs = {c: "rs" + re.match(r"it(\d+)", c)[1] for c in cols}
    assert sorted(int(v[2:]) for v in rs.values()) == list(range(1, 26))
    d["cov_age"] = d["Edad"]
    write("inga_2025_socioemotional_skills", d, skills, [1, 2, 3], ["cov_age"])
    write("inga_2025_resilience_rs25", d, rs, [1, 2, 3, 4, 5, 6, 7], ["cov_age"])


if __name__ == "__main__":
    main()
