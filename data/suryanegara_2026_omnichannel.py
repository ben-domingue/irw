#!/usr/bin/env python3
# Source: https://doi.org/10.6084/m9.figshare.32356992
# DOI: 10.6084/m9.figshare.32356992
# Suryanegara, E., Indradewa, R., Anindita, R., & Alif, M. G. (2026). Patient Survey Omnichannel Healthcare Brand Trust Support Dataset [Data set]. figshare. https://doi.org/10.6084/m9.figshare.32356992
# Data: Patient_Survey_Omnichannel_Healthcare_Brand_Trust_Support_Dataset.csv
# License: CC BY 4.0 (stated in the deposit's DataCite record)
# Codebook: https://ndownloader.figshare.com/files/66375971
# 230 patients. 1 strongly disagree to 5 strongly agree. The item codes come from the deposit's second file, which has the same columns in the same order.
# The facility and the free comments are not used.
# Item text: not shipped -- the wording heads the columns; the trust items look adapted from Chaudhuri & Holbrook (2001) and the others from published scales, and no grant was found.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "suryanegara_2026_omnichannel")
FILES = {
    'Patient_Survey_Omnichannel_Healthcare_Brand_Trust_Support_Dataset.csv': ('https://ndownloader.figshare.com/files/64790946',
        '6536582711c4606a8288fb21b318758be75688e102c321bf70a90d9c8bbfe195'),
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
    d = pd.read_csv(raw('Patient_Survey_Omnichannel_Healthcare_Brand_Trust_Support_Dataset.csv'))
    assert len(d) == 230 and d.shape[1] == 26
    codes = [f"OCI{i}" for i in range(1, 11)] + [f"BT{i}" for i in range(1, 5)] + [f"BA{i}" for i in range(1, 4)]
    old = list(d.columns[8:25])
    assert all(c.startswith("The following statements") for c in old[:10]) and all(c.startswith("To what extent") for c in old[10:])
    d = d.rename(columns=dict(zip(old, codes)))
    d["id"] = range(1, 231)
    d["cov_age_group"] = d["What is your current age?"]
    d["cov_gender"] = d["Gender"].str.lower()
    for c in codes:
        d[c] = d[c].str.extract(r"^(\d)", expand=False).astype(float)
    covs = ["cov_age_group", "cov_gender"]
    write("suryanegara_2026_omnichannel_integration", d, codes[:10], [1, 2, 3, 4, 5], covs)
    write("suryanegara_2026_omnichannel_trust", d, codes[10:14], [1, 2, 3, 4, 5], covs)
    write("suryanegara_2026_omnichannel_advocacy", d, codes[14:], [1, 2, 3, 4, 5], covs)


if __name__ == "__main__":
    main()
