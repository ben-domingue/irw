#!/usr/bin/env python3
# Source: https://doi.org/10.6084/m9.figshare.33779008
# DOI: 10.6084/m9.figshare.33779008
# Fang, B. (2026). Anonymized Survey Data and Questionnaire for Preservice EFL Teachers' Emotional Experiences During Teaching Practicum. figshare.
# Data: Preservice EFL Teacher Emotions Anonymized Survey Data.xlsx
# License: CC BY 4.0 (figshare's DataCite record for the DOI)
# Codebook: Preservice EFL Teachers Emotion Questionnaire.pdf in the deposit
# Chinese student teachers of English, 170 people. Teacher Emotion Inventory (Chen 2016), adapted, 26 items, 1-5.
# item is "TEI" plus the question number that opens the source header. The practicum school is left out.
# Item text: not shipped -- the headers and the PDF give the wording, but the items adapt a published third-party inventory.
# PII: none once the practicum school is left out.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "fang_2026_practicum_emotions")
FILES = {
    "preservice_efl_emotions.xlsx": ("https://ndownloader.figshare.com/files/68617951",
        "c50c7d52722d8e9676304d6dbcb30f9717b5bbf80b1e4c7ce904e95d84400dee"),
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
    d = pd.read_excel(raw("preservice_efl_emotions.xlsx"))
    assert len(d) == 170, d.shape
    d["id"] = range(1, len(d) + 1)
    d["cov_gender"] = d.iloc[:, 1].map({"\u5973": "female", "\u7537": "male"})
    items = {c: f"TEI{str(c).split('.')[0]}" for c in d.columns if str(c).split(".")[0].isdigit()}
    assert list(items.values()) == [f"TEI{i}" for i in range(1, 27)]
    covs = ["cov_gender"]
    d["cov_repeated_row"] = repeated(d, list(items))
    if d["cov_repeated_row"].any():
        print("repeated rows", int(d["cov_repeated_row"].sum()))
        covs.append("cov_repeated_row")
    write("fang_2026_practicum_emotions", d, items, [1, 2, 3, 4, 5], covs)


if __name__ == "__main__":
    main()
