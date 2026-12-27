#!/usr/bin/env python3
# Source: https://doi.org/10.1371/journal.pone.0364487.s002
# DOI: 10.1371/journal.pone.0364487.s002
# Lei, H., Yu, J., & Cheng, B. (2026). Teacher professional ethos and teacher professional development: A three-wave time-separated analysis of professional identity and teaching efficacy. PLOS ONE, 21(12), e0364487. https://doi.org/10.1371/journal.pone.0364487
# Data: pone.0364487.s002.xlsx
# License: CC BY 4.0 (stated on the deposit)
# Codebook: none
# Teachers in China at three time points, 12 and 9 days apart; each scale was given once and people are the same in all sheets. The item code is the part of the column heading before the bar. Self-efficacy answers run 1 to 9, all others 1 to 5.
# Item text: shipped for professional ethos and activity frequency, which the authors developed (English wording of the column headings; the survey was in Chinese); held for identity, self-efficacy and professional development, published scales with no grant found.
# PII: none in the file.
# id is the row position in the source file unless stated above; resp is as recorded unless stated above.

import hashlib
import os
import re
import sys
import urllib.request

import pandas as pd
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from irw_validate._checks import run_qc  # noqa: E402

OUT = os.path.join(ROOT, "automated_finding", "irw_output")
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "lei_2026_teacher")
FILES = {
    'pone.0364487.s002.xlsx': ('https://ndownloader.figshare.com/files/72790168',
        'b4c09cc33b3f7e9683e0c3fe6c5a1e5955fbf0e483ccf45d9b58f921b0885c58'),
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
    book = pd.read_excel(raw(list(FILES)[0]), sheet_name=["T1", "T2", "T3"])
    assert all(book[s]["Participant ID"].tolist() == book["T1"]["Participant ID"].tolist() for s in book)
    for s in book:
        book[s].columns = [str(c).split(" | ")[0].strip() for c in book[s].columns]
    d = book["T1"]
    d["id"] = range(1, len(d) + 1)
    for new, old in (("gender", "Gender"), ("age", "Age"), ("education", "Highest education"), ("teaching_years", "Years of teaching"), ("title", "Professional title"), ("stage", "Teaching stage"), ("subject", "Main subject taught"), ("homeroom_teacher", "Homeroom teacher"), ("school_type", "School type")):
        d["cov_" + new] = d[old]
    covs = [c for c in d.columns if c.startswith("cov_")]
    for name, sheet, prefix, n, top in (("ethos", "T1", "TPES", 27, 5), ("identity", "T1", "PI", 18, 5), ("self_efficacy", "T2", "TSE", 12, 9), ("development", "T3", "TPD", 19, 5), ("dev_frequency", "T3", "PDBF", 10, 5)):
        w = book[sheet].copy()
        items = [c for c in w.columns if re.fullmatch(prefix + r"\d+", c)]
        assert len(items) == n
        w[["id"] + covs] = d[["id"] + covs]
        write("lei_2026_teacher_" + name, w, items, list(range(1, top + 1)), covs)


if __name__ == "__main__":
    main()
