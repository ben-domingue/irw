#!/usr/bin/env python3
# Source: https://ssh.datastations.nl/dataset.xhtml?persistentId=doi:10.17026/DANS-ZH8-WHDN
# DOI: 10.17026/dans-zh8-whdn
# Tasneem, K. A., Zhang, Z., & Sun, S. (2023). When and why voice to higher-up? Declaring the psychological mechanisms of subordinate’s voice behavior in the public sector. PLOS ONE, 18(8), e0285104. https://doi.org/10.1371/journal.pone.0285104
# Data: 136-data.tab
# License: CC0 1.0 (stated on the deposit)
# Codebook: none
# 136 people. The file also has a number made from the end of a telephone number; it is not used.
# Item text: not shipped -- the scales are published ones or adapted from them, with no grant found; the file has item codes only.
# PII: the last digits of telephone numbers are in one column, which is dropped.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "tasneem_2023_voice")
FILES = {
    '136-data.tab': ('https://ssh.datastations.nl/api/access/datafile/217432',
        '9bcc941fcb5f749dc14fa81e812b45768407b831e485b3855f8d002002accb8d'),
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
    d = pd.read_csv(raw('136-data.tab'), sep="\t")
    assert len(d) == 136
    d["id"] = range(1, 137)
    d["cov_sex_code"] = pd.to_numeric(d["sex"], errors="coerce")
    d["cov_education"] = pd.to_numeric(d["edu"], errors="coerce")
    covs = ['cov_sex_code', 'cov_education']
    write("tasneem_2023_voice_support", d, [f"support{i}" for i in range(1, 5)], list(range(1, 7)), covs)
    write("tasneem_2023_voice_guanxi", d, [f"guanxi{i}" for i in range(1, 6)], list(range(1, 7)), covs)
    write("tasneem_2023_voice_psm", d, [f"psm{i}" for i in range(1, 6)], list(range(1, 7)), covs)
    write("tasneem_2023_voice", d, ["voice1", "voic2", "voic3", "voic4", "voic5", "voice6"], list(range(1, 7)), covs)


if __name__ == "__main__":
    main()
