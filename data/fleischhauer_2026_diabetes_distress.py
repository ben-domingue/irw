#!/usr/bin/env python3
# Source: https://doi.org/10.17605/OSF.IO/VJ3DP
# DOI: 10.17605/OSF.IO/VJ3DP (paper 10.1371/journal.pone.0353125)
# Fleischhauer, M., & Hadj-Abo, A. (2026). Comparison of AID Users and Non-Users Regarding Glycemic Control and Diabetes Distress [Data set]. OSF. https://doi.org/10.17605/OSF.IO/VJ3DP
# Data: data.xlsx
# License: CC BY 4.0 (stated on the deposit)
# Codebook: none
# cov_aid_user is 1 for users of an automated insulin delivery system. Subscale means are not used.
# Item text: not shipped -- the file has item numbers only.
# PII: self-made participant codes, replaced by the row position.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "fleischhauer_2026_diabetes_distress")
FILES = {
    'data.xlsx': ('https://osf.io/download/y47at/',
        '11adf50b9b725fbb00671729d91644272262ee9314021fa7bb9857a133d439ed'),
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
    d = pd.read_excel(raw("data.xlsx"))
    d.columns = [c.strip() for c in d.columns]
    d["id"] = range(1, len(d) + 1)
    d["cov_aid_user"] = d["AID"]
    d = d.rename(columns={"hba1c": "cov_hba1c", "age": "cov_age", "gender": "cov_gender_code", "years_diagnosis": "cov_years_since_diagnosis", "education": "cov_education_code"})
    write("fleischhauer_2026_diabetes_distress", d, [f"dds_{i}" for i in range(1, 29)], [1, 2, 3, 4, 5, 6], ["cov_aid_user", "cov_hba1c", "cov_age", "cov_gender_code", "cov_years_since_diagnosis", "cov_education_code"])


if __name__ == "__main__":
    main()
