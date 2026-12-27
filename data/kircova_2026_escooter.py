#!/usr/bin/env python3
# Source: https://doi.org/10.1371/journal.pone.0341194
# DOI: 10.1371/journal.pone.0341194
# Kırçova, İ., Sağlam, M. H., Enginkaya, E., & Konuk, A. (2026). Utility over novelty: How performance expectancy converts hedonic motivation, future expectations, and price sensitivity into private e-scooter purchase intention. PLOS ONE, 21(7), e0341194. https://doi.org/10.1371/journal.pone.0341194
# Data: journal.pone.0341194.s003.csv
# License: CC BY 4.0 (stated in the article)
# Codebook: none
# 338 people. The file has Turkish codes; the item means equal those of Table S3 of the article for these six scales, which names them. APR, AFR and AFNR (9 items) match no scale of the article and are not built.
# Item text: not shipped -- the scales are published ones or adapted from them, with no grant found; the file holds item codes only.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "kircova_2026_escooter")
FILES = {
    'journal.pone.0341194.s003.csv': ('https://journals.plos.org/plosone/article/file?type=supplementary&id=10.1371/journal.pone.0341194.s003',
        'd635ee00cd5097403144c01fd092e59accbc73853b8dd4a4a92fd859b08783d8'),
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
    d = pd.read_csv(raw('journal.pone.0341194.s003.csv'), sep=';')
    assert len(d) == 338
    d["id"] = range(1, 339)
    d.columns = [c.strip("\ufeff") for c in d.columns]
    d["cov_sex_code"] = d["GENDER"]
    covs = ['cov_sex_code']
    write("kircova_2026_escooter_performance", d, [f"PB{i}" for i in range(1, 5)], list(range(1, 6)), covs)
    write("kircova_2026_escooter_competence", d, [f"AY{i}" for i in range(1, 6)], list(range(1, 6)), covs)
    write("kircova_2026_escooter_price", d, [f"SY{i}" for i in range(1, 6)], list(range(1, 6)), covs)
    write("kircova_2026_escooter_innovative", d, [f"YT{i}" for i in range(1, 6)], list(range(1, 6)), covs)
    write("kircova_2026_escooter_autonomy", d, [f"AO{i}" for i in range(1, 6)], list(range(1, 6)), covs)
    write("kircova_2026_escooter_intention", d, [f"SN{i}" for i in range(1, 5)], list(range(1, 6)), covs)


if __name__ == "__main__":
    main()
