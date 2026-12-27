#!/usr/bin/env python3
# Source: https://zenodo.org/records/18601476
# DOI: 10.5281/zenodo.18601476
# Erdemir, N. (2026). Psychological Resilience, Life Satisfaction, and Internet Addiction: A Structural Equation Modeling Approach [Data set]. Zenodo. https://doi.org/10.5281/zenodo.18601476
# Data: yem.sav
# License: CC BY 4.0 (stated on the deposit)
# Codebook: none
# Self-efficacy answers run 1 to 4, the others 1 to 5. Resilience items 2, 4 and 6 are negative and stored as given; the reversed copies (ters) and the means are not used. The names of the scales follow their Turkish codes and the names of the means (SE, SA, PR, DA). The codes of gender are not explained and are not used.
# 2 later rows that repeat the whole of an earlier row are dropped.
# Item text: not shipped -- published scales with no grant found; the file has item codes only.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "erdemir_2026_students")
FILES = {
    'yem.sav': ('https://zenodo.org/api/records/18601476/files/yem.sav/content',
        '85c29471c018d59d04209188a5205ebf39885630b879885f41a9a6c673f2a7a8'),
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
    d = pd.read_spss(raw('yem.sav'), convert_categoricals=False)
    assert len(d) == 510
    items = sorted(set([f"GÖY{i}" for i in range(1, 11)]) | set([f"PS{i}" for i in range(1, 7)]) | set([f"SK{i}" for i in range(1, 13)]) | set([f"DBÖ{i}" for i in range(1, 20)]))
    d = d[~(d.duplicated() & (d[items].nunique(axis=1) >= 3))].reset_index(drop=True)
    assert len(d) == 508
    d["id"] = range(1, 509)
    d["cov_age"] = pd.to_numeric(d["yaş"], errors="coerce")
    covs = ['cov_age']
    write("erdemir_2026_students_self_efficacy", d, [f"GÖY{i}" for i in range(1, 11)], list(range(1, 5)), covs)
    write("erdemir_2026_students_resilience", d, [f"PS{i}" for i in range(1, 7)], list(range(1, 6)), covs)
    write("erdemir_2026_students_social_anxiety", d, [f"SK{i}" for i in range(1, 13)], list(range(1, 6)), covs)
    write("erdemir_2026_students_digital_addiction", d, [f"DBÖ{i}" for i in range(1, 20)], list(range(1, 6)), covs)


if __name__ == "__main__":
    main()
