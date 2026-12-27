#!/usr/bin/env python3
# Source: https://doi.org/10.25403/upresearchdata.28322483
# DOI: 10.25403/upresearchdata.28322483
# Kruger, S., & Segosapelo, K. (2025). Perceived value of artificial intelligence by public sector blue-collar worker in the Johannesburg Metropolitan Public Sector (JMPS) [Data set]. University of Pretoria. https://doi.org/10.25403/upresearchdata.28322483
# Data: data.xlsx
# License: CC BY 4.0 (stated on the deposit)
# Codebook: Instrument.docx of the deposit
# 205 employees of two groups in the public service of South Africa. ID numbers repeat between groups, so id is the row. 1 strongly disagree to 5 strongly agree as headed in the instrument. Free-typed answers and yes/no questions are not used.
# Item text: shipped (instrument and headings of the second data file)
# PII: none in the file.
# id is the row position in the source file unless stated above; resp is as recorded unless stated above.

import hashlib
import os
import re
import sys
import urllib.request

import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from irw_validate._checks import run_qc  # noqa: E402

OUT = os.path.join(ROOT, "automated_finding", "irw_output")
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "kruger_2025_public_sector_ai")
FILES = {
    'data.xlsx': ('https://ndownloader.figshare.com/files/52056626',
        '82a5315ee0f942a5a5c1d91cfe6f03be771ef5c5eaba26824dce5c428164bc84'),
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
    assert len(d) == 205
    d["id"] = range(1, 206)
    d["cov_group"] = d["Group"].astype("Int64")
    d["cov_gender"] = d["Q3_2"].map({1: "male", 2: "female", 3: "non-binary"})
    d["cov_age"] = d["Q3_1"].map({1: "18-25", 2: "26-35", 3: "35-45", 4: "46 and older"})
    covs = ["cov_group", "cov_gender", "cov_age"]
    a = [c for c in d.columns if re.fullmatch(r"Q1_[1-6](_[0-9])?", c)]
    b = [c for c in d.columns if re.fullmatch(r"Q2_[0-9]+(_[0-9])?", c)]
    assert len(a) == 19 and len(b) == 19
    write("kruger_2025_ai_attitudes", d, a, [1, 2, 3, 4, 5], covs)
    write("kruger_2025_ai_management_support", d, b, [1, 2, 3, 4, 5], covs)


if __name__ == "__main__":
    main()
