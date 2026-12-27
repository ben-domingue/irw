#!/usr/bin/env python3
# Source: https://doi.org/10.1371/journal.pone.0363869.s001
# DOI: 10.1371/journal.pone.0363869.s001
# Hu, A. Z., Zhou, Y., & Huang, S. C. (2026). Attitude, not knowledge, is associated with practice behavior in gastroesophageal reflux disease lifestyle counseling: A multicenter cross-sectional survey in Jiangxi, China. PLOS ONE, 21(12), e0363869. https://doi.org/10.1371/journal.pone.0363869
# Data: pone.0363869.s001.xlsx
# License: CC BY 4.0 (stated on the deposit)
# Codebook: none
# A self-made questionnaire on lifestyle advice for patients with gastroesophageal reflux disease. Knowledge is scored 0 and 1. Attitude and practice answers run 1 to 5 as given. Practice items with several choices (Q41, Q46) or other options (Q44) are not built. The city is not used.
# Item text: not shipped -- the file has item codes only.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "hu_2026_nurse_kap")
FILES = {
    'pone.0363869.s001.xlsx': ('https://ndownloader.figshare.com/files/72108185',
        '7cfd427b0440ec439d2fe0ca1c204f0cd0c0963eeaa0a0b1d65e3ef07f364be4'),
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
    d = pd.read_excel(raw('pone.0363869.s001.xlsx'))
    assert len(d) == 543
    d["id"] = range(1, 544)
    d["cov_age"] = d["Q4"]
    covs = ['cov_age']
    write("hu_2026_nurse_kap_knowledge", d, [f"Q{i}" for i in range(11, 29)], list(range(0, 2)), covs)
    write("hu_2026_nurse_kap_attitude", d, [f"Q{i}" for i in range(29, 39)], list(range(1, 6)), covs)
    write("hu_2026_nurse_kap_practice", d, ["Q39", "Q40", "Q42", "Q43", "Q45"], list(range(1, 6)), covs)


if __name__ == "__main__":
    main()
