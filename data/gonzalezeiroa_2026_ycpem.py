#!/usr/bin/env python3
# Source: https://zenodo.org/records/23533022
# DOI: 10.5281/zenodo.23533022
# González-Eiroa, I., Lillo-Navarro, C., González-Vila, V., Germán-Abad, T., Jovellar-Isiegas, P., Ródenas Martínez, M. I., Fagoaga, J., Macías-Merlo, L., Alonso-Martín, M., Pousada-García, T., & Robles-García, V. (2026). Cross-cultural adaptation, validation and psychometric properties of the Young Children Participation and Environment Measure (YC-PEM) to use in Spain [Data set]. Zenodo. https://doi.org/10.5281/zenodo.23533022
# Data: Database_YC-PEM_Spain_.xlsx
# License: CC BY 4.0 (stated on the deposit)
# Codebook: none
# Caregivers of 274 children aged 0 to 5 in Spain answer about the child; id is the child.
# YC-PEM, Spanish version. Prefix F is frequency (0 never to 7), Inv involvement (1-5), E environment (1-4); H home, S daycare or school, C community.
# Involvement is 0 exactly where frequency is 0 (three cells apart), so 0 there means the child does not take part; those cells are left out.
# Desired change is left out: its yes/no columns do not agree with the columns for the type of change, and nothing explains why.
# The environment codes 1-4 are not labelled in the deposit. Region, free-text columns and diagnosis details are left out.
# Item text: not shipped -- item numbers only; needs the Spanish YC-PEM.
# PII: none; free-text columns are not read into the output.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "gonzalezeiroa_2026_ycpem")
FILES = {
    'Database_YC-PEM_Spain_.xlsx': ('https://zenodo.org/api/records/23533022/files/Database%20YC-PEM%20Spain%20.xlsx/content',
        'b50ad55b6b6a3f1af6d1381e8fbe00e5f0bd284c096ef077d26d40fefc5e6530'),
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
    d = pd.read_excel(raw("Database_YC-PEM_Spain_.xlsx"))
    assert len(d) == 274 and d["record_id"].is_unique
    d["id"] = d["record_id"]
    d["cov_child_age"] = d["age"]
    covs = ["cov_child_age"]
    sec = {"H": (13, 13), "S": (3, 16), "C": (11, 17)}
    freq = [f"F{s}_{i}" for s, (n, _) in sec.items() for i in range(1, n + 1)]
    inv = [f"Inv{s}_{i}" for s, (n, _) in sec.items() for i in range(1, n + 1)]
    env = [f"E{s}_{i}" for s, (_, n) in sec.items() for i in range(1, n + 1)]
    write("gonzalezeiroa_2026_ycpem_frequency", d, freq, list(range(8)), covs)
    write("gonzalezeiroa_2026_ycpem_involvement", d, inv, [1, 2, 3, 4, 5], covs)
    write("gonzalezeiroa_2026_ycpem_environment", d, env, [1, 2, 3, 4], covs)


if __name__ == "__main__":
    main()
