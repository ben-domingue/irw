#!/usr/bin/env python3
# Source: https://zenodo.org/records/23330523
# DOI: 10.5281/zenodo.23330523
# Huang, K. C. (2026). Enabling, Inhibiting, and Protective Beliefs in Older Adults' Mobile-Payment Adoption Intention: Integrating Payment-Specific Beliefs with UTAUT and UTAUT2 Drivers [Data set]. Zenodo. https://doi.org/10.5281/zenodo.23330523
# Data: Data_JuHui-KuoChen_-Final_email_.xlsx
# License: CC BY 4.0 (stated on the deposit)
# Codebook: none
# Answers run 1 to 5; the risk items hold 1 to 3 only. The blocks TRD, PC and PV are not built: the deposit does not say what they stand for. The codes of the background questions are not explained and are not used.
# Item codes and construct names follow the code prefixes of the file and the title of the study.
# Item text: not shipped -- the scales are published ones or adapted from them, with no grant found; the file has item codes only.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "huang_2026_mobile_pay")
FILES = {
    'Data_JuHui-KuoChen_-Final_email_.xlsx': ('https://zenodo.org/api/records/23330523/files/Data%20(JuHui-KuoChen)-Final%20(email).xlsx/content',
        '1a7ac833bb38d53f513f3b7205f4ce05dcd6166674ac2868483ec7363bb4e3f0'),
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
    d = pd.read_excel(raw('Data_JuHui-KuoChen_-Final_email_.xlsx'))
    assert len(d) == 130
    d["id"] = range(1, 131)
    covs = []
    write("huang_2026_mobile_pay_risk", d, [f"PR{i}" for i in range(1, 6)], list(range(1, 4)), covs)
    write("huang_2026_mobile_pay_trust", d, [f"TRU{i}" for i in range(1, 5)], list(range(1, 6)), covs)
    write("huang_2026_mobile_pay_security", d, [f"PS{i}" for i in range(1, 5)], list(range(1, 6)), covs)
    write("huang_2026_mobile_pay_self_efficacy", d, [f"CSE{i}" for i in range(1, 6)], list(range(1, 6)), covs)
    write("huang_2026_mobile_pay_financial_literacy", d, [f"FL{i}" for i in range(1, 5)], list(range(1, 6)), covs)
    write("huang_2026_mobile_pay_ee", d, [f"EE{i}" for i in range(1, 5)], list(range(1, 6)), covs)
    write("huang_2026_mobile_pay_pe", d, [f"PE{i}" for i in range(1, 6)], list(range(1, 6)), covs)
    write("huang_2026_mobile_pay_si", d, [f"SI{i}" for i in range(1, 5)], list(range(1, 6)), covs)
    write("huang_2026_mobile_pay_fc", d, [f"FC{i}" for i in range(1, 5)], list(range(1, 6)), covs)
    write("huang_2026_mobile_pay_bi", d, [f"BI{i}" for i in range(1, 6)], list(range(1, 6)), covs)


if __name__ == "__main__":
    main()
