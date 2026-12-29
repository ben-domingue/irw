#!/usr/bin/env python3
# Source: https://zenodo.org/records/14172293
# DOI: 10.5281/zenodo.14172293
# Halim, E., Gui, A., Manuaba, I. A. I. S. D., & Condrobimo, A. R. (2024). Optimizing Artificial Intelligence (AI) Chatbot Customer Service in Small and Medium Enterprises (SMEs) in E-Marketplace [Data set]. Zenodo. https://doi.org/10.5281/zenodo.14172293
# Data: data.xlsx
# License: CC BY 4.0 (stated on the deposit)
# Codebook: none
# 132 users of a chatbot in customer service in Indonesia. Headings of five blocks repeat the code of the first item; items there are numbered by position in the block.
# Item text: not shipped -- the file has item codes only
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "halim_2024_chatbot")
FILES = {
    'data.xlsx': ('https://zenodo.org/api/records/14172293/files/Open%20Data%20207.xlsx/content',
        'b3db7fefd2108d4cea35278822103b772ecf6fed98428a843d5b06aa6a1e9d49'),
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
    d = pd.read_excel(raw("data.xlsx"), header=None)
    heads = [str(c).strip() for c in d.iloc[0]]
    d = d.iloc[1:].reset_index(drop=True)
    assert len(d) == 132
    names, seen = [], {}
    for c in heads:
        stem = re.sub(r"\d+$", "", c)
        seen[stem] = seen.get(stem, 0) + 1
        names.append(f"{stem}{seen[stem]}")
        assert c == names[-1] or c == stem + "1"
    d.columns = names
    d["id"] = range(1, 133)
    for name, code in (("information_quality", "INQ"), ("system_quality", "SYQ"), ("service_quality", "SEQ"), ("trust", "TRU"), ("satisfaction", "SAT"), ("ease_of_use", "PEOU"),
                       ("usefulness", "PU"), ("intention", "BI"), ("con", "CON"), ("continuance", "CI")):
        write("halim_2024_chatbot_" + name, d, [f"{code}{i}" for i in range(1, seen[code] + 1)], [1, 2, 3, 4, 5], [])


if __name__ == "__main__":
    main()
