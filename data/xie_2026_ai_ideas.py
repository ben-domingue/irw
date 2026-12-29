#!/usr/bin/env python3
# Source: https://doi.org/10.6084/m9.figshare.34696239
# DOI: 10.6084/m9.figshare.34696239
# Xie, W. (2026). AI assistance, psychological ownership and the evaluation of creative ideas, Study 1 [Data set]. figshare. https://doi.org/10.6084/m9.figshare.34696239
# Data: study1_data.csv
# License: CC BY 4.0 (stated on the deposit)
# Codebook: https://ndownloader.figshare.com/files/70315791
# 260 participants, 18 to 30, generate ideas with (treat = 1) or without (treat = 0) AI assistance; the authors analyse the 253 who pass the attention check.
# Items 1-7, on the idea they chose: psychological ownership (po1-po7; 1-4 felt ownership, 5-6 contribution, 7 liking), championing the idea (champ1-16).
# Also attitudes toward AI (aiatt1-10) and narcissism (nar1-8). Idea ratings by three experts and the bets are left out.
# Item text: not shipped -- the readme gives three of the ownership items only.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "xie_2026_ai_ideas")
FILES = {
    'study1_data.csv': ('https://ndownloader.figshare.com/files/70315803',
        'c535a1b103f4553900b0f873092eaebda5462dd8d74f405d18039c1b886184fc'),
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
    d = pd.read_csv(raw("study1_data.csv"))
    assert len(d) == 260 and d["pid"].is_unique
    d["id"] = d["pid"]
    d["treat"] = d["condition"]
    d["cov_age"] = d["age"]
    d["cov_gender_code"] = d["gender"]
    d["cov_attention_pass"] = d["attention_pass"]
    for name, stem, n in [("idea_ownership", "po", 7), ("idea_championing", "champ", 16), ("ai_attitudes", "aiatt", 10), ("narcissism", "nar", 8)]:
        write(f"xie_2026_{name}", d, [f"{stem}{i}" for i in range(1, n + 1)], list(range(1, 8)), ["treat", "cov_age", "cov_gender_code", "cov_attention_pass"])


if __name__ == "__main__":
    main()
