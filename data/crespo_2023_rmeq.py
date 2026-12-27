#!/usr/bin/env python3
# Source: https://doi.org/10.6084/m9.figshare.23617635
# DOI: 10.6084/m9.figshare.23617635
# Crespo, R. (2023). rMEQ, Rosenberg, SWLS, MOS.sav [Data set]. figshare. https://doi.org/10.6084/m9.figshare.23617635
# Data: rMEQ_Rosenberg_SWLS_MOS.sav
# License: CC BY 4.0 (stated in the deposit's DataCite record)
# Codebook: none
# Social support answers run 1 to 5, self-esteem 1 to 4, life satisfaction 1 to 7; morningness items have their own points per answer. The deposit stores the five negative self-esteem items (2, 5, 8, 9 and 10) reversed: its negative subscore is the plain sum of these five and rises with the positive one. They are returned to the answer given (5 - x).
# Item text: not shipped -- published scales whose owners reserve rights or give no grant; the file has item codes only.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "crespo_2023_rmeq")
FILES = {
    'rMEQ_Rosenberg_SWLS_MOS.sav': ('https://ndownloader.figshare.com/files/41439636',
        'ed9e51e734c550f77d9c00d2992db0bc4e1f73cd36d92bf1e7286764954a781f'),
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
    d = pd.read_spss(raw('rMEQ_Rosenberg_SWLS_MOS.sav'), convert_categoricals=False)
    for i in (2, 5, 8, 9, 10):
        d[f"Ros{i}"] = 5 - d[f"Ros{i}"]
    assert len(d) == 345
    d["id"] = range(1, 346)
    d["cov_gender"] = d["Sexo"].map({1.0: 'female', 2.0: 'male'})
    d["cov_age"] = d["Edad"]
    d["cov_partner"] = d["Estado_civil"].map({1.0: 'no partner', 2.0: 'partner'})
    d["cov_education"] = d["Nivel_estudios"].map({0.0: 'none', 1.0: 'primary', 2.0: 'secondary', 3.0: 'vocational', 4.0: 'university'})
    d["cov_work"] = d["Situacion_laboral"].map({1.0: 'student', 2.0: 'studies and works', 3.0: 'works', 4.0: 'neither'})
    covs = ['cov_gender', 'cov_age', 'cov_partner', 'cov_education', 'cov_work']
    write("crespo_2023_rmeq", d, [f"rMEQ{i}" for i in range(1, 6)], list(range(0, 7)), covs)
    write("crespo_2023_rmeq_mos_support", d, [f"MOS{i}" for i in range(1, 20)], list(range(1, 6)), covs)
    write("crespo_2023_rmeq_rses", d, [f"Ros{i}" for i in range(1, 11)], list(range(1, 5)), covs)
    write("crespo_2023_rmeq_swls", d, [f"SWLS{i}" for i in range(1, 6)], list(range(1, 8)), covs)


if __name__ == "__main__":
    main()
