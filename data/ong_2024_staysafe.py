#!/usr/bin/env python3
# Source: https://figshare.com/articles/dataset/Raw_Data_-_StaySafe_Philippines/25383205
# DOI: 10.6084/m9.figshare.25383205
# Ong, A. K. S., Prasetyo, Y. T., Tapiceria, R. P. K. M., Nadlifatin, R., & Gumasing, M. J. J. (2024). Factors affecting the intention to use COVID-19 contact tracing application “StaySafe PH”: Integrating protection motivation theory, UTAUT2, and system usability theory. PLOS ONE, 19(8), e0306701. https://doi.org/10.1371/journal.pone.0306701
# Data: DummyCode-StaySafe.sav
# License: CC BY 4.0 (stated on the deposit)
# Codebook: none
# 1 to 5. The file has the answers only.
# 47 later rows that repeat the whole of an earlier row are dropped.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "ong_2024_staysafe")
FILES = {
    'DummyCode-StaySafe.sav': ('https://ndownloader.figshare.com/files/44975020',
        '722a282cf946dc2c305c6f967ab5373fc0feef2badb620634336866fdfbcdefb'),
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
    d = pd.read_spss(raw('DummyCode-StaySafe.sav'), convert_categoricals=False)
    assert len(d) == 646
    items = sorted(set([f"UDV{i}" for i in range(1, 6)]) | set([f"UV{i}" for i in range(1, 6)]) | set([f"PV{i}" for i in range(1, 6)]) | set([f"PS{i}" for i in range(1, 6)]) | set([f"PE{i}" for i in range(1, 6)]) | set([f"EE{i}" for i in range(1, 6)]) | set([f"SI{i}" for i in range(1, 6)]) | set([f"HM{i}" for i in range(1, 6)]) | set([f"HB{i}" for i in range(1, 6)]) | set([f"BI{i}" for i in range(1, 6)]) | set([f"AU{i}" for i in range(1, 6)]) | set([f"SUS{i}" for i in range(1, 11)]))
    d = d[~(d.duplicated() & (d[items].nunique(axis=1) >= 3))].reset_index(drop=True)
    assert len(d) == 599
    d["id"] = range(1, 600)
    covs = []
    write("ong_2024_staysafe_delta", d, [f"UDV{i}" for i in range(1, 6)], list(range(1, 6)), covs)
    write("ong_2024_staysafe_vaccine", d, [f"UV{i}" for i in range(1, 6)], list(range(1, 6)), covs)
    write("ong_2024_staysafe_vulnerability", d, [f"PV{i}" for i in range(1, 6)], list(range(1, 6)), covs)
    write("ong_2024_staysafe_severity", d, [f"PS{i}" for i in range(1, 6)], list(range(1, 6)), covs)
    write("ong_2024_staysafe_performance", d, [f"PE{i}" for i in range(1, 6)], list(range(1, 6)), covs)
    write("ong_2024_staysafe_effort", d, [f"EE{i}" for i in range(1, 6)], list(range(1, 6)), covs)
    write("ong_2024_staysafe_influence", d, [f"SI{i}" for i in range(1, 6)], list(range(1, 6)), covs)
    write("ong_2024_staysafe_hedonic", d, [f"HM{i}" for i in range(1, 6)], list(range(1, 6)), covs)
    write("ong_2024_staysafe_habit", d, [f"HB{i}" for i in range(1, 6)], list(range(1, 6)), covs)
    write("ong_2024_staysafe_intention", d, [f"BI{i}" for i in range(1, 6)], list(range(1, 6)), covs)
    write("ong_2024_staysafe_use", d, [f"AU{i}" for i in range(1, 6)], list(range(1, 6)), covs)
    write("ong_2024_staysafe_sus", d, [f"SUS{i}" for i in range(1, 11)], list(range(1, 6)), covs)


if __name__ == "__main__":
    main()
