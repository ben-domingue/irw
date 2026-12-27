#!/usr/bin/env python3
# Source: https://zenodo.org/records/24124070
# DOI: 10.5281/zenodo.24124070
# Tsuji, H. (2026). Data and R Code for "The Developmental Structure of Mental State Language: A Construct Modeling Approach Using Item Response Theory" [Data set]. Zenodo. https://doi.org/10.5281/zenodo.24124070
# Data: R_IRT_MSLdata.xlsx, study2_97item.xlsx, study2_56item.xlsx
# License: CC BY 4.0 (stated on the deposit)
# Codebook: https://zenodo.org/api/records/24124070/files/MSL_97item_Bilingual_Japanese_English_updated.xlsx/content
# Japanese children, checklist of 97 words for mental states, 0 no, 1 yes (the child says the word). cov_study tells the three samples apart: Study 1 (5,151 children), Study 2 with all 97 words (107), Study 2 with the 56-word short list (166).
# The word numbers (MST01 to MST100, three are missing) are the same in all three files. The vocabulary score and the gender code of Study 2 (1/2, not explained) are not used.
# Item text: shipped (word list in Japanese with the authors' English, MSL_97item_Bilingual_Japanese_English_updated.xlsx).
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "tsuji_2026_mental_state_language")
FILES = {
    'R_IRT_MSLdata.xlsx': ('https://zenodo.org/api/records/24124070/files/R_IRT_MSLdata.xlsx/content',
        '7b98361d8921c32fd8657e9ab15f37b51de628c50f990272b484e88532cdcc1d'),
    'study2_97item.xlsx': ('https://zenodo.org/api/records/24124070/files/study2_97item.xlsx/content',
        'ceaef19b69dc62b718e64e646843c807c287403df1996c0c69554b567b580164'),
    'study2_56item.xlsx': ('https://zenodo.org/api/records/24124070/files/study2_56item.xlsx/content',
        'd276c299fd76448bccd4e8af63dc94f7f3a959fa91ba1f6163479b34e1452531'),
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
    parts, last = [], 0
    for name, study, n in (("R_IRT_MSLdata.xlsx", "study 1", 5151), ("study2_97item.xlsx", "study 2, 97 words", 107), ("study2_56item.xlsx", "study 2, 56 words", 166)):
        x = pd.read_excel(raw(name), sheet_name="Sheet1")
        assert len(x) == n
        x["id"] = range(last + 1, last + n + 1)
        x["cov_study"] = study
        x["cov_age_months"] = x["age_ms"]
        last += n
        parts.append(x)
    d = pd.concat(parts, ignore_index=True)
    words = sorted((c for c in d.columns if c.startswith("MST")), key=lambda c: int(c[3:]))
    assert len(words) == 97
    write("tsuji_2026_mental_state_language", d, words, [0, 1], ["cov_study", "cov_age_months"])


if __name__ == "__main__":
    main()
