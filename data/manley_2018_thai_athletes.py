#!/usr/bin/env python3
# Source: https://osf.io/4jxbz/
# DOI: 
# Manley, H., Jarukasemthawee, S., & Pisitsungkagarn, K. (2018). The effect of narcissistic admiration and rivalry on mental toughness in Thai athletes [Data set]. OSF. https://osf.io/4jxbz/
# Data: DataNarcMT.csv
# License: CC BY 4.0 (stated on the deposit)
# Codebook: none
# Thai athletes, 309 people. No DOI on the deposit.
# self_mental_toughness: A_01-08, 1-5. rses: Rosenberg Self-Esteem Scale, D_01-10, 1-4; items 2, 5, 6 and 9 are deposited reversed and are turned back to the answer given, 5 - x.
# narq: Narcissistic Admiration and Rivalry Questionnaire, E_01-18, 1-6. coach_mental_toughness: the coach rates the athlete, S_01-06, 1-7; rater is the coach's number.
# Sport is a number without labels and is left out, as is disability.
# Item text: not shipped -- item codes only in the deposit; the article (Personality and Individual Differences 148, 2019) is not open. The Rosenberg scale is public domain, but which Thai version was used is not stated.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "manley_2018_thai_athletes")
FILES = {
    'DataNarcMT.csv': ('https://osf.io/download/kv7n2/',
        '081db3edd1edfefe7004c24770c982965f078b6d22257cd424610c1cbe7541b7'),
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
    d = pd.read_csv(raw("DataNarcMT.csv"))
    assert len(d) == 309 and d["ID"].is_unique
    d["id"] = d["ID"]
    d["cov_age"] = d["Age"]
    d["rater"] = d["CoachID"].astype("Int64")
    write("manley_2018_self_mental_toughness", d, [f"A_{i:02d}" for i in range(1, 9)], [1, 2, 3, 4, 5], ["cov_age"])
    rse = {(f"D{i}_Reversed" if i in (2, 5, 6, 9) else f"D_{i:02d}"): f"D_{i:02d}" for i in range(1, 11)}
    write("manley_2018_rses", d, rse, [1, 2, 3, 4], ["cov_age"], undo=["D_02", "D_05", "D_06", "D_09"], top=5)
    write("manley_2018_narq", d, [f"E_{i:02d}" for i in range(1, 19)], [1, 2, 3, 4, 5, 6], ["cov_age"])
    write("manley_2018_coach_mental_toughness", d, [f"S_{i:02d}" for i in range(1, 7)], [1, 2, 3, 4, 5, 6, 7], ["rater", "cov_age"])


if __name__ == "__main__":
    main()
