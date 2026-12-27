#!/usr/bin/env python3
# Source: https://doi.org/10.3389/fpubh.2024.1363450.s002
# DOI: 10.3389/fpubh.2024.1363450.s002
# Xie, D., Zhu, X., Zhang, X., Jiang, Z., Wang, X., & Liu, T. (2024). Research on the correlation between clinical nurses’ self-efficacy, future time perspective, and occupational burnout [Data set]. Frontiers. https://doi.org/10.3389/fpubh.2024.1363450.s002
# Data: Table_1.xlsx
# License: CC BY 4.0 (stated on the deposit)
# Codebook: the column headings give the wording
# 529 clinical nurses in China. The item code is the scale and the number at the start of the heading. Statements are as answered: burnout items 10 to 15 and some of the future time perspective items run the other way. Covariate codes have no key in the file and are given as recorded. The time of submission and the total are not used.
# Item text: not shipped -- the headings have the Chinese wording of the Maslach Burnout Inventory-General Survey, the General Self-Efficacy Scale and the future scale of the Zimbardo Time Perspective Inventory, published scales with no grant found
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "xie_2024_nurse_burnout")
FILES = {
    'Table_1.xlsx': ('https://ndownloader.figshare.com/files/47088961',
        'a9c3debc0751639cd564a3671ff66c48f6dd9b3c958ce56311c662a7afc33847'),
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
    d = pd.read_excel(raw("Table_1.xlsx"))
    assert len(d) == 529
    d["id"] = range(1, 530)
    names = {"你的性别": "gender", "你的年龄": "age_group", "你的婚姻": "marital_status", "你的最高学历": "education", "你的工龄": "years_worked_group", "你的职称": "professional_title"}
    d = d.rename(columns={a: "cov_" + b for a, b in names.items()})
    covs = ["cov_" + b for b in names.values()]
    cols = list(d.columns)
    start = next(i for i, c in enumerate(cols) if str(c).startswith("1、"))
    for name, first, k, top in (("burnout", start, 15, 7), ("self_efficacy", start + 15, 10, 4), ("future_time", start + 25, 13, 5)):
        block = {c: f"{name}_{int(re.match(r'[0-9]+', str(c))[0])}" for c in cols[first:first + k]}
        assert list(block.values()) == [f"{name}_{i}" for i in range(1, k + 1)]
        write("xie_2024_nurse_" + name, d, block, list(range(1, top + 1)), covs)


if __name__ == "__main__":
    main()
