#!/usr/bin/env python3
# Source: https://osf.io/5nry8/
# DOI: 
# Condon, D. M., Kay, C. S., & Weston, S. J. (2021). Does the wording of personality items matter? [Data set]. OSF. https://osf.io/5nry8/
# Data: data_time1.csv, data_time2_A.csv, data_time2_B.csv, data_time2_C.csv, data_time2_D.csv
# License: CC BY 4.0 (stated on the deposit)
# Codebook: https://osf.io/download/be2ws/
# US online participants, 997 people (one more left at the consent question and is not read in). Experiment on item wording.
# 40 trait adjectives, 1 very inaccurate to 6 very accurate. An item is an adjective in one wording: _a the adjective only, _b "to be", _c "tend to be",
# _d "see myself as someone who tends to be" (matched to the file's randomizer columns; all fit).
# wave 1: every adjective in one wording, assigned at random. wave 2: the same session, a wording drawn at random for each adjective.
# wave 3: a later retest in the first wording; codes ending in i are _b, _c and _d with the pronoun "I" in front, drawn at random (approved protocol).
# The smaller files of the same names in the deposit hold a pilot and are not used.
# rt is the time to page submission in seconds (the page moved on when an answer was chosen).
# The time of relaxed_c in wave 3 is in a column the source misnames t_relaxed_c_33.
# Item text: shipped -- adjective from the column name, frame from item_wording_approved_protocol.docx in the deposit.
# PII: the platform participant code links the files, and is replaced by the row position; state, ethnicity and income are left out.
# id is the row position in the source file unless stated above; resp is as recorded unless stated above.

import hashlib
import os
import sys
import urllib.request

import pandas as pd
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from irw_validate._checks import run_qc  # noqa: E402

OUT = os.path.join(ROOT, "automated_finding", "irw_output")
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "condon_2021_item_wording")
FILES = {
    'data_time1.csv': ('https://osf.io/download/6z45v/',
        'a8340c05e88a12b8779aed4bef9bd6d000b86f475537fac79e6cfdf6a7116997'),
    'data_time2_A.csv': ('https://osf.io/download/9qs65/',
        '3738e0f2339bbefcd7f5bc6baaf21844422bb3552227e2f73dfe62237af2ee5d'),
    'data_time2_B.csv': ('https://osf.io/download/rk8sj/',
        '4017010846a179aa4dad1f9d0dfc0d1bef1441bf31154412185ecfe8e7e329f4'),
    'data_time2_C.csv': ('https://osf.io/download/682cd4ed8244d1d649cacb72/',
        '5c7725676a4adae81e11e3c1fcb9625064f68c2b8ef86857e11ebff00233b4c4'),
    'data_time2_D.csv': ('https://osf.io/download/uw3nk/',
        '525513dcdd116f85463ddc7d697f966397e38637ab61b838d5e4a99d6efa99b5'),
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
    words = {"Very inaccurate": 1, "Moderately inaccurate": 2, "Slightly inaccurate": 3, "Slightly accurate": 4, "Moderately accurate": 5, "Very accurate": 6}
    one = pd.read_csv(raw("data_time1.csv"), low_memory=False)
    assert len(one) == 998 and one["proid"].is_unique
    one["id"] = range(1, 999)
    one["cov_age"] = pd.to_numeric(one["age"], errors="coerce")
    one["cov_gender"] = one["sex"].str.lower()
    one["cov_education"] = one["edu"]
    agreed = one["consent"] == "I agree"
    assert agreed.sum() == 997
    key = one.loc[agreed, ["proid", "id", "cov_age", "cov_gender", "cov_education"]]
    parts = []


    def add(d, pattern):
        cols = {c: re.match(pattern, c) for c in d.columns if not c.startswith(("t_", "fl_"))}
        for c, m in cols.items():
            if not m:
                continue
            t = f"t_{c}_page_submit"
            if c == "relaxed_c_3":
                t = "t_relaxed_c_33_page_submit"
            x = pd.DataFrame({"proid": d["proid"], "resp": d[c], "rt": d[t]})
            x = x[x["resp"].notna()].copy()
            g = m.groupdict()
            x["item"] = f"{g['word']}_{g['form']}{g.get('variant') or ''}"
            x["wave"] = 3 if "_3" in c else 2 if c.endswith("_2") else 1
            parts.append(x)


    add(one[agreed], r"(?P<word>.+)_(?P<form>[abcd])(?:_2)?$")
    for form in "ABCD":
        two = pd.read_csv(raw(f"data_time2_{form}.csv"), low_memory=False)
        assert two["proid"].is_unique and two["proid"].isin(one["proid"]).all()
        add(two, r"(?P<word>.+)_(?P<form>[abcd])_3(?P<variant>i?)$")
    long = pd.concat(parts, ignore_index=True).merge(key, on="proid", how="inner")
    assert set(long["resp"]) == set(words)
    long["resp"] = long["resp"].map(words)
    long["rt"] = long["rt"].where(long["rt"] > 0)
    assert long["item"].str.rsplit("_", n=1).str[0].nunique() == 40
    long = long[["id", "item", "resp", "wave", "rt", "cov_age", "cov_gender", "cov_education"]].sort_values(["wave", "id", "item"])
    assert not long.duplicated(["id", "item", "wave"]).any()
    fails = [c for c in run_qc(long, permitted_values=[1, 2, 3, 4, 5, 6]) if c.status == "fail"]
    assert not fails, fails
    os.makedirs(OUT, exist_ok=True)
    long.to_csv(os.path.join(OUT, "condon_2021_item_wording.csv"), index=False)
    print(f"condon_2021_item_wording: {long['id'].nunique()} ids, {long['item'].nunique()} items, {len(long)} rows, "
          f"by wave {long.groupby('wave')['id'].nunique().to_dict()}, {long['rt'].isna().sum()} without rt")


if __name__ == "__main__":
    main()
