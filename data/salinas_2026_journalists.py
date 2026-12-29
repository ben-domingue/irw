#!/usr/bin/env python3
# Source: https://doi.org/10.21950/SIEZ93
# DOI: 10.21950/SIEZ93
# Salinas Fernández, J. L., Ruiz-Iñiguez, R., Burgos Julián, F. A., & Santed-Germán, M. Á. (2026). Validation of the Spanish version of the Turnover Intention Scale (TIS-6) in Spanish journalists [Data set]. e-cienciaDatos. https://doi.org/10.21950/SIEZ93
# Data: 02._MuestraCorregida.xlsx
# License: CC BY 4.0 (CC BY 4.0 on the e-cienciaDatos record)
# Codebook: 08_CODEBOOK.txt
# Working journalists in Spain, 758 people. Stress items of the DASS-21 (7, 0-3), Perceived Stress Scale (PSS-10, 0-4), Maslach Burnout Inventory General Survey (15, 0-6) and Turnover Intention Scale (TIS-6, 1-5).
# Reversed copies (names ending in R or I) are left out. The same sample is deposited again at doi:10.21950/6UT1YS.
# Item text: not shipped; the codebook names the scales and gives no wording.
# PII: region, media outlet and salary are left out.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "salinas_2026_journalists")
FILES = {
    "02._MuestraCorregida.xlsx": ("https://edatos.consorciomadrono.es/api/access/datafile/86243?format=original",
        "f6d527b5178d93ff231accb588ebfbe3e8795e80bed6161d2bdedea2b1f06363"),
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
    d = pd.read_excel(raw("02._MuestraCorregida.xlsx"))
    assert len(d) == 758
    d["id"] = range(1, 759)
    d["cov_gender"], d["cov_age"], d["cov_years_experience"], d["cov_responsibility"], d["cov_hours_worked"] = d["Género"], d["Edad"], d["Experincia"], d["Nivel Responsabilidad"], d["Horas trabajadas"]
    covs = ["cov_gender", "cov_age", "cov_years_experience", "cov_responsibility", "cov_hours_worked"]
    write("salinas_2026_dass_stress", d, [f"DASS{i}" for i in range(1, 8)], [0, 1, 2, 3], covs)
    write("salinas_2026_pss10", d, [f"PSS{i}" for i in range(1, 11)], [0, 1, 2, 3, 4], covs)
    write("salinas_2026_mbi", d, [f"MBI{i}" for i in range(1, 16)], [0, 1, 2, 3, 4, 5, 6], covs)
    write("salinas_2026_tis6", d, [f"TIS{i}" for i in range(1, 7)], [1, 2, 3, 4, 5], covs)


if __name__ == "__main__":
    main()
