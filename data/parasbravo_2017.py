#!/usr/bin/env python3
# Source: https://doi.org/10.1371/journal.pone.0184147
# DOI: 10.1371/journal.pone.0184147
# Parás-Bravo, P., Salvadores-Fuentes, P., Alonso-Blanco, C., Paz-Zulueta, M., Santibañez-Margüello, M., Palacios-Ceña, D., Boixadera-Planas, E., & Fernández-de-las-Peñas, C. (2017). The impact of muscle relaxation techniques on the quality of life of cancer patients, as measured by the FACT-G questionnaire. PLOS ONE, 12(10), e0184147. https://doi.org/10.1371/journal.pone.0184147
# Data: journal.pone.0184147.s009.xlsx
# License: CC BY 4.0 (stated in the article)
# Codebook: none
# 272 patients, at the start (wave 1) and at the end (wave 2). The answers are as given; the negative items are not reversed. The sums are not used.
# Item text: not shipped -- codes only; the FACT-G is licensed by FACIT.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "parasbravo_2017")
FILES = {
    'journal.pone.0184147.s009.xlsx': ('https://journals.plos.org/plosone/article/file?type=supplementary&id=10.1371/journal.pone.0184147.s009',
        'fb3cde2e4de3290cfd8b32323b7ad66c4702431b6adc4c23a7970d3bc8b92c27'),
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
    d = pd.read_excel(raw('journal.pone.0184147.s009.xlsx'))
    assert len(d) == 272
    d["id"] = range(1, 273)
    d["cov_age"] = d['age']
    scales = {
        'factg': (['GP1', 'GP2', 'GP3', 'GP4', 'GP5', 'GP6', 'GP7', 'GE1', 'GE2', 'GE3', 'GE4', 'GE5', 'GE6', 'GF1', 'GF2', 'GF3', 'GF4', 'GF5', 'GF6', 'GF7', 'GS1', 'GS2', 'GS3', 'GS4', 'GS5', 'GS6', 'GS7'], 0, 4),
    }
    every = [c for v in scales.values() for c in v[0]]
    covs = ['cov_age']
    rows = []
    for w, tag in ((1, "_I"), (2, "_F")):
        x = d[["id"] + covs + [c + tag for c in every]].copy()
        x.columns = ["id"] + covs + every
        x["wave"] = w
        rows.append(x)
    d = pd.concat(rows, ignore_index=True)
    covs = ["wave"] + covs
    for name, (items, lo, hi) in scales.items():
        write("parasbravo_2017_" + name, d, items, list(range(lo, hi + 1)), covs)


if __name__ == "__main__":
    main()
