#!/usr/bin/env python3
# Source: https://journals.plos.org/plosone/article?id=10.1371/journal.pone.0325463
# DOI: 10.1371/journal.pone.0325463
# Nakyaze, E., Pesner, M., Sklar, M., Nakintu, E., Magill, E. B., Nankunda, J., Kimaka, R., & Murokora, D. (2025). Benefits of psychosocial support for adolescent mothers on infant development and maternal mental wellbeing in Rakai and Kyotera, Uganda: Quasi-experimental study. PLOS One, 20(12), e0325463. https://doi.org/10.1371/journal.pone.0325463
# Data: pone.0325463.s002.xlsx, pone.0325463.s003.xlsx
# License: CC BY 4.0 (stated on the deposit)
# Codebook: none
# Adolescent mothers in Rakai and Kyotera, Uganda, and their infants.
# SRQ-20 (Self-Reporting Questionnaire): 749 mothers, id is the source's SB number, wave 0, 1, 2; 0 no, 1 yes. Codes 2 and 9 are not explained and the
# file's symptom scores do not count them as yes; those cells are left out. The item code is the source's column header, cut off by the source.
# Ages and Stages Questionnaire: 472 infants at 2 months and 472 at 12 months, one row each; the two forms have different items, so they are two tables,
# and the file does not link them. 0 not yet, 5 sometimes, 10 yes. Scores and cut-offs are left out, as are staff number, tribe and religion.
# The files do not say who received the programme.
# Item text: SRQ-20 shipped, WHO's English form matched to the column headers; asked in Luganda. ASQ not shipped -- a commercial test.
# PII: none; the free-text comments column is not used.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "nakyaze_2025_uganda_mothers")
FILES = {
    'pone.0325463.s002.xlsx': ('https://ndownloader.figshare.com/files/60144476',
        'e15b940900a4eb43a61028bb05e143e43e97018c443c3c04f003c1ffb2d0f182'),
    'pone.0325463.s003.xlsx': ('https://ndownloader.figshare.com/files/60144479',
        '657b160b4601fbcfb1a1c1e229c52b7c843c2218c3810697421b171e95100f56'),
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
    d = pd.read_excel(raw("pone.0325463.s003.xlsx"))
    assert len(d) == 2115
    d["id"] = d["SB"]
    d["wave"] = d["time of assessment "]
    srq = list(d.columns[2:22])
    write("nakyaze_2025_srq20", d, srq, [0, 1], ["wave"])
    d = pd.read_excel(raw("pone.0325463.s002.xlsx"))
    assert len(d) == 944 and d["reportid"].is_unique
    items = [f"{area}{i}" for area in ["communication", "grossmotor", "finemotor", "problemsolving", "personalsocial"] for i in range(1, 7)]
    for months in (2, 12):
        x = d[d["time"] == months].copy()
        assert len(x) == 472
        x["id"] = x["reportid"]
        write(f"nakyaze_2025_asq_{months}mo", x, items, [0, 5, 10], [])


if __name__ == "__main__":
    main()
