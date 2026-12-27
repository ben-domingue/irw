#!/usr/bin/env python3
# Source: https://zenodo.org/records/21881401
# DOI: 10.5281/zenodo.21881401
# Verina, B. Z., Majela, G., Sadina, Z. B., & Sudiana (2026). Measuring AI-Driven Usability and User Satisfaction in Indonesia's Digital Tax Governance System: A PLS-SEM Analysis [Data set]. Zenodo. https://doi.org/10.5281/zenodo.21881401
# Data: and_User_Satisfaction_in_Indonesia_s_Digital_Tax_Governance_System_A_PLS-SEM_Analysis.xlsx
# License: CC BY 4.0 (stated on the deposit)
# Codebook: none
# Answers run 1 to 5. The description names the constructs; ME is taken as minimized errors and MR as memorability, because only MR has next to no weight on satisfaction (0.08), as the description says of memorability. The description gives 215 respondents; the file has 238 rows.
# Item text: not shipped -- the scales are published ones or adapted from them, with no grant found; the file has item codes only.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "verina_2026_tax")
FILES = {
    'and_User_Satisfaction_in_Indonesia_s_Digital_Tax_Governance_System_A_PLS-SEM_Analysis.xlsx': ('https://zenodo.org/api/records/21881401/files/Processed%20Data%20-%20Measuring%20AI-Driven%20Usability%20and%20User%20Satisfaction%20in%20Indonesia%E2%80%99s%20Digital%20Tax%20Governance%20System%20A%20PLS-SEM%20Analysis.xlsx/content',
        'a5945824feab2fd521a88b4ef6130368249028436717cd8eb265280fe99ea79a'),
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
    d = pd.read_excel(raw('and_User_Satisfaction_in_Indonesia_s_Digital_Tax_Governance_System_A_PLS-SEM_Analysis.xlsx'))
    assert len(d) == 238
    d["id"] = range(1, 239)
    covs = []
    write("verina_2026_tax_errors", d, [f"ME{i}" for i in range(1, 6)], list(range(1, 6)), covs)
    write("verina_2026_tax_learnability", d, [f"LU{i}" for i in range(1, 6)], list(range(1, 6)), covs)
    write("verina_2026_tax_efficiency", d, [f"EF{i}" for i in range(1, 6)], list(range(1, 6)), covs)
    write("verina_2026_tax_memorability", d, [f"MR{i}" for i in range(1, 6)], list(range(1, 6)), covs)
    write("verina_2026_tax_ai", d, [f"AM{i}" for i in range(1, 6)], list(range(1, 6)), covs)
    write("verina_2026_tax_satisfaction", d, [f"US{i}" for i in range(1, 6)], list(range(1, 6)), covs)


if __name__ == "__main__":
    main()
