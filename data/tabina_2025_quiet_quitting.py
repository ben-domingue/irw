#!/usr/bin/env python3
# Source: https://doi.org/10.6084/m9.figshare.30464594
# DOI: 10.6084/m9.figshare.30464594
# Tabina, N. P., Luthfiani, N. K. A., Endrasuari, D. F., Setyawati, I., & Herlina, M. G. (2025). The Role of Quality of Work Life, Perceived Organizational Support, Career Development in Preventing Quiet Quitting Among Gen Z and Millennials [Data set]. figshare. https://doi.org/10.6084/m9.figshare.30464594
# Data: Quiet_Quitting_Raw_data.xlsx
# License: CC BY 4.0 (stated on the deposit)
# Codebook: https://ndownloader.figshare.com/files/59122184
# 200 Generation Z and Millennial employees in Indonesia; the deposit's second workbook holds the same answers. 1 strongly disagree to 5 strongly agree.
# Quiet quitting (QQ, 7), quality of work life (QWL, 25), perceived organizational support (POS, 8), career development (CD, 11).
# POS3 and POS6 are worded against the company yet correlate positively with the rest; the deposit does not say whether they were reversed.
# The item code is the bracketed code at the start of each column header. Income, province and industry are left out.
# Item text: not shipped -- Indonesian wording is in the column headers; the support items are the SPOS and the source of the other three was not found.
# PII: none; the name column holds Responden 1 and so on, and is not used.
# id is the row position in the source file unless stated above; resp is as recorded unless stated above.

import hashlib
import os
import sys
import urllib.request

import pandas as pd
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from irw_validate._checks import run_qc  # noqa: E402

OUT = os.path.join(ROOT, "automated_finding", "irw_output")
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "tabina_2025_quiet_quitting")
FILES = {
    'Quiet_Quitting_Raw_data.xlsx': ('https://ndownloader.figshare.com/files/59122181',
        'd643f6b35de8b544d71536347b66e0ec3071b0e24ff353c30f8bf4785f4a0f4c'),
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
    d = pd.read_excel(raw("Quiet_Quitting_Raw_data.xlsx"))
    assert len(d) == 200
    d["id"] = range(1, 201)
    d["cov_gender"] = d["Jenis Kelamin"].str.strip().map({"Laki - laki": "male", "Perempuan": "female"})
    d["cov_generation"] = d["Generasi"].str.split().str[0].map({"Milenial": "millennial", "Z": "generation Z"})
    assert d[["cov_gender", "cov_generation"]].notna().all().all()
    codes = {c: m[1] for c in d.columns if (m := re.match(r"\((\w+)\)", str(c)))}
    for name, stem, n in [("quiet_quitting", "QQ", 7), ("quality_work_life", "QWL", 25), ("org_support", "POS", 8), ("career_development", "CD", 11)]:
        items = {c: k for c, k in codes.items() if re.fullmatch(stem + r"\d+", k)}
        assert len(items) == n and len(set(items.values())) == n
        write(f"tabina_2025_{name}", d, items, [1, 2, 3, 4, 5], ["cov_gender", "cov_generation"])


if __name__ == "__main__":
    main()
