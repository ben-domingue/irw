#!/usr/bin/env python3
# Source: https://doi.org/10.17605/OSF.IO/U8V4A
# DOI: 10.17605/OSF.IO/U8V4A
# Emerson, N., Oga-Baldwin, W. L. Q., & Kono, Y. (2026). Alleviating Frustration to Foster Competence: A Piecewise Growth Model of Motivation Through Writing With an AI Group Member [Data set]. OSF. https://doi.org/10.17605/OSF.IO/U8V4A
# Data: data.csv, codebook.xlsx
# License: CC BY 4.0 (stated on the deposit)
# Codebook: 01_data/p2_quant_codebook.xlsx
# The data file has no header; the codebook lists the columns in order. wave is the survey wave (1 to 3) in a course where groups wrote with an AI group member. Composites and use counts of the AI tool are not used.
# Item text: not shipped -- 08_questionnaire_supplement/questionnaire_supplement.pdf has the wording in Japanese and English: items adapted from the BPNSFS and from Skinner et al. (2009), without a located grant.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "emerson_2026_ai_writing")
FILES = {
    'data.csv': ('https://osf.io/download/6a2532aa9a2da71b0d6d83ea/',
        '10bd6bf761ab35a52020f1d236dc0a49825df346cb74585b306ce53131f0dba7'),
    'codebook.xlsx': ('https://osf.io/download/6affbd389b2b58dea85cba8b/',
        'd7e34b6cc598b6a8a9089e828e39f0eb51c5b3ee9249fb4a1f4b896e2b3a13e3'),
}


def raw(name):
    """Download once, check the sha256, return the local path."""
    url, sha = FILES[name]
    os.makedirs(CACHE, exist_ok=True)
    path = os.path.join(CACHE, name)
    if not os.path.exists(path):
        req = urllib.request.Request(url, headers={"User-Agent": "irw-pipeline/1.0"})
        with urllib.request.urlopen(req, timeout=1200) as r:
            body = r.read()
        assert hashlib.sha256(body).hexdigest() == sha, name + " changed at the source"
        with open(path, "wb") as fh:
            fh.write(body)
    with open(path, "rb") as fh:
        assert hashlib.sha256(fh.read()).hexdigest() == sha, name + " changed at the source"
    return path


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
    d = pd.read_csv(raw("data.csv"), header=None, encoding="utf-8-sig", na_values=["-99"])
    n = {"as": 3, "rs": 4, "cs": 4, "ee": 3, "af": 4, "rf": 3, "cf": 3}
    book = pd.read_excel(raw("codebook.xlsx"), sheet_name=1).iloc[:, 1].astype(str).str.strip().tolist()
    assert len(book) >= d.shape[1], len(book)
    d.columns = book[: d.shape[1]]
    parts = []
    for w in (1, 2, 3):
        end = "" if w == 1 else f"_w{w}"
        x = d[["id", "gender", "level", "grade"] + [f"{p}{i}{end}" for p in n for i in range(1, n[p] + 1)]].copy()
        x.columns = ["id", "gender", "level", "grade"] + [f"{p}{i}" for p in n for i in range(1, n[p] + 1)]
        x["wave"] = w
        parts.append(x)
    x = pd.concat(parts, ignore_index=True)
    x["cov_gender"] = x["gender"].map({1: "male", 2: "female"})
    x["cov_english_level"], x["cov_year_of_study"] = x["level"], x["grade"]
    covs = ["wave", "cov_gender", "cov_english_level", "cov_year_of_study"]
    pick = lambda *ps: [f"{p}{i}" for p in ps for i in range(1, n[p] + 1)]
    write("emerson_2026_need_satisfaction", x, pick("as", "rs", "cs"), [1, 2, 3, 4, 5], covs)
    write("emerson_2026_need_frustration", x, pick("af", "rf", "cf"), [1, 2, 3, 4, 5], covs)
    write("emerson_2026_emotional_engagement", x, pick("ee"), [1, 2, 3, 4, 5], covs)


if __name__ == "__main__":
    main()
