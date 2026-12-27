#!/usr/bin/env python3
# Source: https://osf.io/bjqfx
# DOI: 10.1371/journal.pone.0319937 (paper; the OSF project osf.io/bjqfx has no DOI)
# Teichmann, B. (2024). Validation of Ethics Questionnaires [Data set]. OSF. https://osf.io/bjqfx
# Data: data.xlsx
# License: CC BY 4.0 (stated on the deposit)
# Codebook: none; the workbook has the item numbers and the German wording above the answers
# The item codes are the block (bfi, cs, esjq, epq) and the item number printed in row 3 of the workbook. Occupation and the other free-text columns are not used.
# Item text: not shipped -- the headings have the German wording of published scales without a located grant (BFI-10, Consequentialist Scale, Ethical Standards of Judgment Questionnaire, Ethics Position Questionnaire).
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "teichmann_2024_ethics")
FILES = {
    'data.xlsx': ('https://osf.io/download/2bwn3/',
        '3c46b648a8fd8ef22dd7c237239f5f012d63b1667e151dc4d145bed93daab023'),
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
    x = pd.read_excel(raw("data.xlsx"), header=None)
    names = {}
    for prefix, first, n in (("bfi", 14, 10), ("cs", 24, 10), ("esjq", 34, 12), ("epq", 46, 10)):
        for i in range(n):
            assert int(x.iat[2, first + i]) == i + 1, (prefix, i)
            names[first + i] = f"{prefix}_{i + 1}"
    d = x.iloc[4:].rename(columns=names).reset_index(drop=True)
    d = d[pd.to_numeric(d["bfi_1"], errors="coerce").notna()]
    d["id"] = range(1, len(d) + 1)
    d["cov_sex"] = d[1].map({"männlich": "male", "weiblich": "female", "divers": "diverse"})
    d["cov_age"] = pd.to_numeric(d[2], errors="coerce")
    d["cov_religiosity"] = pd.to_numeric(d[9], errors="coerce")
    covs = ["cov_sex", "cov_age", "cov_religiosity"]
    for table, prefix, n in (("bfi10", "bfi", 10), ("consequentialism", "cs", 10), ("ethical_judgment", "esjq", 12), ("ethics_position", "epq", 10)):
        write("teichmann_2024_" + table, d, [f"{prefix}_{i}" for i in range(1, n + 1)], [1, 2, 3, 4, 5], covs)


if __name__ == "__main__":
    main()
