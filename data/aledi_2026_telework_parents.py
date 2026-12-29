#!/usr/bin/env python3
# Source: https://zenodo.org/records/19870190
# DOI: 10.5281/zenodo.19870190
# Aledi, J., & Mourão, L. (2026). Comparison between fathers and mothers in telework: mental health, work-family conflict, and professional development [Data set]. Zenodo. https://doi.org/10.5281/zenodo.19870190
# Data: Repositório_v2.xlsx
# License: CC BY 4.0 (stated on the deposit)
# Codebook: https://zenodo.org/records/19870190/files/Reposit%C3%B3rio_v2.xlsx
# Brazilian parents who worked from home during the pandemic, 234 people.
# Telework self-efficacy, 7 items (SS social, HS technical); professional development, 4 items; work-to-family (CTF) and family-to-work (CFT) conflict, 5 items each; all 1-5. DASS-21, 0-3.
# State, job contract and childcare details are left out.
# Item text: shipped for DASS-21 (official English form; the Portuguese stems in the workbook's Dictionary sheet are a translation with no terms found). Not shipped for the other three -- their Portuguese wording is in the same sheet, but the source scales were not found.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "aledi_2026_telework_parents")
FILES = {
    'Repositório_v2.xlsx': ('https://zenodo.org/api/records/19870190/files/Reposit%C3%B3rio_v2.xlsx/content',
        'cb1f239c6ef8af379d2011bc1bc97d009c59b3703231c52bf66fac9d4685244f'),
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
    d = pd.read_excel(raw('Repositório_v2.xlsx'), sheet_name="Database")
    assert len(d) == 234 and d["ID"].is_unique
    d["id"] = d["ID"]
    d["cov_gender"] = d["Sexo"].map({1: "female", 2: "male"})
    d["cov_age"] = d["Idade"]
    d["cov_n_children"] = d["Filhos"]
    covs = ["cov_gender", "cov_age", "cov_n_children"]
    five = [1, 2, 3, 4, 5]
    write("aledi_2026_telework_self_efficacy", d, ["SS1", "SS2", "SS3", "SS4", "HS1", "HS2", "HS3"], five, covs)
    write("aledi_2026_professional_development", d, [f"DP{i}" for i in range(1, 5)], five, covs)
    write("aledi_2026_work_family_conflict", d, [f"{p}{i}" for p in ("CTF", "CFT") for i in range(1, 6)], five, covs)
    write("aledi_2026_dass21", d, [f"{p}{i}" for p in ("STRESS", "ANSIED", "DEPRES") for i in range(1, 8)], [0, 1, 2, 3], covs)


if __name__ == "__main__":
    main()
