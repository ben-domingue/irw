#!/usr/bin/env python3
# Source: https://zenodo.org/records/25649489
# DOI: 10.5281/zenodo.25649489
# Usmawati, S., Chairunnisa, N. L. R., Anggita, A. B., Kurnia, R. E., Abelia, E. A., & Saefudin, M. A. (2026). Data, Analysis Files, and Supplementary Materials for Templer's Death Anxiety Scale Indonesian Adaptation and Validation [Data set]. Zenodo. https://doi.org/10.5281/zenodo.25649489
# Data: Raw_Data_DAS.xlsx
# License: CC BY 4.0 (stated on the deposit)
# Codebook: https://zenodo.org/api/records/25649489/files/Comparison%20of%20Original%20and%20Indonesian-adapted%20DAS%20Items.xlsx/content
# 407 people aged 16 to 62 in Indonesia. Death Anxiety Scale, 15 true/false items; resp is the answer given (1 true, 0 false).
# The file also holds reversed copies of items 2, 3, 5, 6, 7 and 15 (suffix _R, exactly 1 - x); they are not used.
# Item text: not shipped -- Indonesian and English wording is in the deposit's "Comparison of Original and Indonesian-adapted DAS Items.xlsx"; the scale is
# copyright Taylor & Francis (Templer 1970) and its terms have not been checked.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "usmawati_2026_das")
FILES = {
    'Raw_Data_DAS.xlsx': ('https://zenodo.org/api/records/25649489/files/Raw%20Data%20DAS.xlsx/content',
        'c54ddc7aaa8f2b0827ac717e8150002954a5d38c45875cd4d2615440780f0a6e'),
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
    d = pd.read_excel(raw("Raw_Data_DAS.xlsx"))
    assert len(d) == 407 and d["ID"].is_unique
    d["id"] = d["ID"]
    d["cov_age"] = d["Age"]
    d["cov_gender"] = d["Gender"].str.lower()
    d["cov_education"] = d["Education"]
    write("usmawati_2026_das", d, [f"DAS_{i:02d}" for i in range(1, 16)], [0, 1], ["cov_age", "cov_gender", "cov_education"])


if __name__ == "__main__":
    main()
