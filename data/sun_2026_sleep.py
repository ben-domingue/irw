#!/usr/bin/env python3
# Source: https://doi.org/10.1371/journal.pone.0356270
# DOI: 10.1371/journal.pone.0356270
# Sun, M., Peng, M., Gu, J., Liu, H., Wang, X., Li, C., Xu, L., Zhao, L., Zhou, B., Wu, L., Dong, X., & Han, F. (2026). Reliability and validity of the Chinese version of Global Sleep Assessment Questionnaire in adult patients with sleep disorders. PLOS ONE, 21(8), e0356270. https://doi.org/10.1371/journal.pone.0356270
# Data: journal.pone.0356270.s003.xlsx
# License: CC BY 4.0 (stated in the article)
# Codebook: none
# 201 patients. 0 never to 3 always.
# Item text: not shipped -- codes only; the GSAQ is a published instrument and the article's S1 file holds the wording, no grant found.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "sun_2026_sleep")
FILES = {
    'journal.pone.0356270.s003.xlsx': ('https://journals.plos.org/plosone/article/file?type=supplementary&id=10.1371/journal.pone.0356270.s003',
        '8938f0f6d4f39f95650d312f26df8e724784a4098013ed4c9870d9d9ad68c6b5'),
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
    d = pd.read_excel(raw('journal.pone.0356270.s003.xlsx'))
    assert len(d) == 201
    d["id"] = range(1, 202)
    d["cov_age"] = d["Age (years)"]
    d["cov_gender"] = d["Gender"]
    scales = {
        'gsaq': ([f"Q{i}" for i in range(1, 12)], 0, 3),
    }
    covs = ['cov_age', 'cov_gender']
    for name, (items, lo, hi) in scales.items():
        write("sun_2026_sleep_" + name, d, items, list(range(lo, hi + 1)), covs)


if __name__ == "__main__":
    main()
