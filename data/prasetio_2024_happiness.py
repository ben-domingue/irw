#!/usr/bin/env python3
# Source: https://doi.org/10.6084/m9.figshare.27179817
# DOI: 10.6084/m9.figshare.27179817
# Prasetio, C. E., Christia, M., Saleh, A. Y., & Sianipar, A. (2024). Dataset for Psychometric Properties of Subjective Happiness Scale in Indonesian Context [Data set]. figshare. https://doi.org/10.6084/m9.figshare.27179817
# Data: Dataset_for_Psychometric_Properties_of_Subjective_Happiness_Scale.xlsx
# License: CC BY 4.0 (stated in the deposit's DataCite record)
# Codebook: none
# Life satisfaction and happiness answers run 1 to 7, GHQ-12 answers 0 to 3 as scored in the file. The deposit stores the fourth happiness item reversed (SHS4_R); it is returned to the answer given (8 - x) and named SHS4. The town is not used.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "prasetio_2024_happiness")
FILES = {
    'Dataset_for_Psychometric_Properties_of_Subjective_Happiness_Scale.xlsx': ('https://ndownloader.figshare.com/files/49682115',
        '1fc1db6da8f803e81beff9206fcf036216de8c7b9a122f39a8af86d28d3bf932'),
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
    d = pd.read_excel(raw('Dataset_for_Psychometric_Properties_of_Subjective_Happiness_Scale.xlsx'), sheet_name="Data")
    d["SHS4"] = 8 - d["SHS4_R"]
    assert len(d) == 1464
    d["id"] = range(1, 1465)
    d["cov_age"] = d["Age"]
    d["cov_gender"] = d["Gender"]
    d["cov_education"] = d["Educational History"]
    d["cov_job_status"] = d["Job Status"]
    covs = ['cov_age', 'cov_gender', 'cov_education', 'cov_job_status']
    write("prasetio_2024_happiness_swls", d, [f"SWLS{i}" for i in range(1, 6)], list(range(1, 8)), covs)
    write("prasetio_2024_happiness_shs", d, [f"SHS{i}" for i in range(1, 5)], list(range(1, 8)), covs)
    write("prasetio_2024_happiness_ghq12", d, [f"GHQ{i}" for i in range(1, 13)], list(range(0, 4)), covs)


if __name__ == "__main__":
    main()
