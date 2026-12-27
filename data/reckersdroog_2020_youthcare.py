#!/usr/bin/env python3
# Source: https://doi.org/10.1371/journal.pone.0238858
# DOI: 10.1371/journal.pone.0238858
# Reckers-Droog, V., Goorden, M., Kaminer, Y., van Domburgh, L., Brouwer, W., & Hakkaart-van Roijen, L. (2020). Presentation and validation of the Abbreviated Self Completion Teen-Addiction Severity Index (ASC T-ASI): A preference-based measure for use in health-economic evaluations. PLOS ONE, 15(9), e0238858. https://doi.org/10.1371/journal.pone.0238858
# Data: journal.pone.0238858.s003.xlsx
# License: CC BY 4.0 (stated in the article)
# Codebook: none
# 167 young people of 12 to 18 in mental health care or closed youth care. SDQ: not true 0, somewhat true 1, certainly true 2, as given (the RSDQ_ copies that are turned round are not used).
# ASC T-ASI: no problem 0 to a very big problem 4 in seven areas; 32 to 40 people answered again after two weeks (wave 2). Text on conditions and medicines is not kept.
# Item text: not shipped -- published questionnaires (SDQ, and the T-ASI from which the ASC T-ASI was made).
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "reckersdroog_2020_youthcare")
FILES = {
    'journal.pone.0238858.s003.xlsx': ('https://journals.plos.org/plosone/article/file?type=supplementary&id=10.1371/journal.pone.0238858.s003',
        '3305820d5bf5e9bbb97e141d128c69eaf286c272f7ca6261b2394eb03ceece98'),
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
    d = pd.read_excel(raw('journal.pone.0238858.s003.xlsx'))
    assert len(d) == 167
    d["id"] = range(1, 168)
    d["cov_age"] = pd.to_numeric(d["Leeftijd"], errors="coerce")
    sdq = {c: re.sub(r"_T10?$", "", c) for c in d.columns if c.startswith("SDQ_")}
    m = {"niet waar": 0, "een beetje waar": 1, "zeker waar": 2}
    norm = lambda s: s.astype(str).str.strip().str.lower()
    sdq = {c: i for c, i in sdq.items() if norm(d[c]).isin(m).sum() > 100}
    assert len(sdq) == 25 and len(set(sdq.values())) == 25, len(sdq)
    for c in sdq:
        d[c] = norm(d[c]).map(m)
    write("reckersdroog_2020_youthcare_sdq", d, sdq, [0, 1, 2], ["cov_age"])


    def size(v):
        v = str(v).strip().lower()
        for start, k in (("ik heb geen", 0), ("ik heb een klein", 1), ("ik heb een redelijk", 2), ("ik heb een groot", 3), ("ik heb een heel groot", 4)):
            if v.startswith(start):
                return k


    areas = ["mg", "sc", "we", "fam", "sr_rl", "just", "ggh"]
    parts = []
    for w, t in ((1, "T0"), (2, "T1")):
        x = d[["id", "cov_age"]].copy()
        for a in areas:
            x["ASCTASI_" + a] = d[f"ASCTASI_{a}_{t}"].map(size)
        x["wave"] = w
        parts.append(x)
    write("reckersdroog_2020_youthcare_tasi", pd.concat(parts, ignore_index=True), ["ASCTASI_" + a for a in areas], [0, 1, 2, 3, 4], ["wave", "cov_age"])


if __name__ == "__main__":
    main()
