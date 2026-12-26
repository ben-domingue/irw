#!/usr/bin/env python3
# Source: https://zenodo.org/records/20603547
# DOI: 10.5281/zenodo.20603547
# Cou, E., Veggie, C., & Irawan, D. A. (2026). Dataset Aligning Values, Halting Withdrawal: The Conditional Effects of Green HR and GWLB on Quiet Quitting in the Gen Z Workforce, Mediated by PO Fit and Moderated by POS [Data set]. Zenodo. https://doi.org/10.5281/zenodo.20603547
# Data: n_HR_and_GWLB_on_Quiet_Quitting_in_the_Gen_Z_Workforce_Mediated_by_PO_Fit_and_Moderated_by_POS..xlsx
# License: CC BY 4.0 (stated on the deposit)
# Codebook: none
# 290 people, all items 1-5, no demographics. The title names the outcome (DV, quiet quitting, 6 items), the mediator (person-organization fit, 4)
# and the moderator (perceived organizational support, 7). IV1 (5) and IV2 (8) are not told apart (green HR and green work-life balance) and are left out.
# cov_repeated_row marks later rows that repeat an earlier row's answers to all items of the tables below.
# Item text: not shipped -- item codes only.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "cou_2026_quiet_quitting")
FILES = {
    'n_HR_and_GWLB_on_Quiet_Quitting_in_the_Gen_Z_Workforce_Mediated_by_PO_Fit_and_Moderated_by_POS..xlsx': ('https://zenodo.org/api/records/20603547/files/Dataset%20Aligning%20Values%2C%20Halting%20Withdrawal_%20The%20Conditional%20Effects%20of%20Green%20HR%20and%20GWLB%20on%20Quiet%20Quitting%20in%20the%20Gen%20Z%20Workforce%2C%20Mediated%20by%20PO%20Fit%20and%20Moderated%20by%20POS..xlsx/content',
        '2a5e751ffdc870f478ca51327a81356b71bb4106bc0b9e802f9abe2fd1e41901'),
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
    d = pd.read_excel(raw('n_HR_and_GWLB_on_Quiet_Quitting_in_the_Gen_Z_Workforce_Mediated_by_PO_Fit_and_Moderated_by_POS..xlsx'))
    assert d.shape == (290, 30)
    d["id"] = range(1, 291)
    ALL = list(d.columns[:30])
    d["cov_repeated_row"] = repeated(d, ALL)
    for name, stem, n in [("quiet_quitting", "DV", 6), ("person_org_fit", "MEDIATING", 4), ("org_support", "MODERATING", 7)]:
        write(f"cou_2026_{name}", d, [f"{stem}_{i}" for i in range(1, n + 1)], [1, 2, 3, 4, 5], ["cov_repeated_row"])


if __name__ == "__main__":
    main()
