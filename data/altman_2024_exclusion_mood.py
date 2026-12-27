#!/usr/bin/env python3
# Source: https://doi.org/10.5061/dryad.v6wwpzh2v
# DOI: 10.5061/dryad.v6wwpzh2v
# Altman, M., Martin, L. W., Chiu, C., Northover, S. B., Huang, S., Goegan, S., Maslej, M. M., Hollon, S. D., Mulsant, B. H., & Andrews, P. W. (2024). An experimental paradigm for triggering a depressive syndrome. Emotion, 24(6). https://doi.org/10.1037/emo0001338
# Data: CyberMLCNF.xlsx
# License: CC0 1.0 (stated on the deposit)
# Codebook: https://datadryad.org/api/v2/files/3000826/download
# 134 people rated 16 mood words three times: before the ball game (wave 1) and at two later points (waves 2 and 3).
# treat is 1 for people left out of the game and 0 for people included. cov_word_condition is the kind of words they memorized. The pilot study of the deposit (67 people) is not built.
# A full stop in the file is a missing answer. Diagnoses, totals and rated scores are not kept.
# Item text: shipped (the words themselves, listed in the README).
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "altman_2024_exclusion_mood")
FILES = {
    'CyberMLCNF.xlsx': ('https://datadryad.org/api/v2/files/3000820/download',
        '9876b050a643f57c20a69f88c28b0cfc9b4f85139909a29f7eab354ea32dbfa4'),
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
    d = pd.read_excel(raw('CyberMLCNF.xlsx'))
    assert len(d) == 134 and d["ID"].is_unique
    d["id"] = range(1, 135)
    words = ["Sad", "Low", "Dep", "Down", "Wor", "Tense", "Uneasy", "Anx", "Nerv", "Peace", "Calm", "Cont", "Joy", "Satis", "Over", "Happy"]
    parts = []
    for w in (1, 2, 3):
        x = d[["id", "Cond", "WordCond"] + [f"{a}{w}" for a in words]].copy()
        x.columns = ["id", "treat", "cov_word_condition"] + words
        x["wave"] = w
        parts.append(x)
    x = pd.concat(parts, ignore_index=True).replace(".", None)
    x["cov_word_condition"] = x["cov_word_condition"].map({1: "primed", 0: "neutral"})
    write("altman_2024_exclusion_mood", x, words, list(range(1, 10)), ["wave", "treat", "cov_word_condition"])


if __name__ == "__main__":
    main()
