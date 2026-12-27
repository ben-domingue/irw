#!/usr/bin/env python3
# Source: https://zenodo.org/records/15590902
# DOI: 10.5281/zenodo.15590902
# Aryanto, R., Hirawan, S., Fideli, J., & Wijaya, B. (2025). The Influence of Knowledge to Attitude and Impact on Social Media Promotion Practices of MSMEs Entrepreneurs [Data set]. Zenodo. https://doi.org/10.5281/zenodo.15590902
# Data: data.xlsx
# License: CC BY 4.0 (stated on the deposit)
# Codebook: none
# 299 owners of small businesses in and around Bandung, Indonesia. Place and the social media questions are not used.
# Item text: not shipped -- the file has item codes only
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "aryanto_2025_msme")
FILES = {
    'data.xlsx': ('https://zenodo.org/api/records/15590902/files/Data%20The%20Influence%20of%20Knowledge%20to%20Attitude%20and%20Impact%20on%20Social%20Media%20Promotion%20Practices%20of%20MSMEs%20Entrepreneurs.xlsx/content',
        'ef754f77124b784e87ab3bfffd9c32d43fcf8fe96658b07179a495438776e934'),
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
    assert len(d) == 299
    d["id"] = range(1, 300)
    for i, name in ((2, "gender"), (3, "net_income"), (4, "turnover"), (5, "education"), (7, "occupation")):
        d["cov_" + name] = d.iloc[:, i].astype(str).str.strip()
    covs = ["cov_gender", "cov_net_income", "cov_turnover", "cov_education", "cov_occupation"]
    for name, code in (("knowledge", "PM"), ("attitude", "SM"), ("practice", "PP")):
        write("aryanto_2025_msme_" + name, d, [f"{code}{i}" for i in range(1, 7)], [1, 2, 3, 4, 5], covs)


if __name__ == "__main__":
    main()
