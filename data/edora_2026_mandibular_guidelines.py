#!/usr/bin/env python3
# Source: https://doi.org/10.6084/m9.figshare.31566211.v1
# DOI: 10.6084/m9.figshare.31566211.v1
# Edora, B. D., & Lapeña, J. F. F., Jr. (2026). Knowledge, Attitude, and Practices of Selected Filipino Surgeons regarding the Clinical Practice Guidelines on the Management of Isolated Mandibular Body Fractures in Adults [Data set]. figshare. https://doi.org/10.6084/m9.figshare.31566211.v1
# Data: DOH_KAP_STUDY_RESPONSES.xlsx
# License: CC BY 4.0 (CC BY 4.0 on the DataCite record)
# Codebook: none
# Surgeons and surgeons in training in the Philippines, 299 who consented. Attitude and practice statements on mandibular fracture guidelines, 10 each, 1 disagree, 2 undecided, 3 agree.
# Codes A1-10 and P1-10 are the block and the number at the start of each column heading, which is the statement.
# The 15 multiple-choice knowledge questions are left out: the deposit has no answer key. Training status is left out (free combinations of specialties).
# Item text: shipped (column headings).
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "edora_2026_mandibular_guidelines")
FILES = {
    'DOH_KAP_STUDY_RESPONSES.xlsx': ('https://ndownloader.figshare.com/files/62509084',
        '80317c44a6c23974b694fe96bf922344b023b4026e638b92ee256f887f5943c7'),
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
    d = pd.read_excel(raw("DOH_KAP_STUDY_RESPONSES.xlsx"))
    d = d[d.iloc[:, 1] == "Yes"].reset_index(drop=True)
    assert len(d) == 299
    d["id"] = range(1, 300)
    heads = list(d.columns[19:39])
    assert [h.strip().split(".")[0] for h in heads] == [str(i) for i in range(1, 11)] * 2
    assert heads[0].startswith("1. A 43 year old") and "routinely request a panoramic" in heads[10]
    code = {"Disagree": 1, "Undecided": 2, "Agree": 3}
    for h in heads:
        assert set(d[h].dropna()) <= set(code)
        d[h] = d[h].map(code)
    write("edora_2026_attitude", d, {h: f"A{i}" for i, h in enumerate(heads[:10], 1)}, [1, 2, 3], [])
    write("edora_2026_practice", d, {h: f"P{i}" for i, h in enumerate(heads[10:], 1)}, [1, 2, 3], [])


if __name__ == "__main__":
    main()
