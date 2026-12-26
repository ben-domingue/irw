#!/usr/bin/env python3
# Source: https://doi.org/10.6084/m9.figshare.32118910
# DOI: 10.6084/m9.figshare.32118910
# Liu, K. (2026). Offloading Without Abdicating: Generative AI, Cognitive Offloading, and Pedagogical Creativity in Physical Education Lesson Planning [Data set]. figshare. https://doi.org/10.6084/m9.figshare.32118910
# Data: dataset.xlsx
# License: CC BY 4.0 (stated on the deposit)
# Codebook: none
# 648 physical education teachers in China, surveyed three times; each scale is given once, at the time in its column name (T1, T2, T3).
# Five scales of 5 items, 1-7. The answer codes of the demographic columns are not explained, so they are shipped as codes.
# Item text: not shipped -- item codes only.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "liu_2026_pe_teachers")
FILES = {
    'dataset.xlsx': ('https://ndownloader.figshare.com/files/64084822',
        '024a657d409ea2cfed53418680f4e37a757a7b22dd69305874f7ac8ff32fdac8'),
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
    d = pd.read_excel(raw("dataset.xlsx"))
    assert len(d) == 648
    d["id"] = range(1, 649)
    covs = {"1.  Gender": "cov_gender_code", "2. Years of teaching PE": "cov_teaching_years_code", "3. Main teaching stage": "cov_teaching_stage_code",
            "4. School type": "cov_school_type_code", "5. Overall experience with generative AI tools": "cov_ai_experience"}
    d = d.rename(columns=covs)
    for name, stem in {"ai_lesson_planning": "T1_GALP", "ai_pedagogical_literacy": "T1_AIPL", "productive_offloading": "T2_PCO",
                       "delegative_offloading": "T2_DCO", "pedagogical_creativity": "T3_PC"}.items():
        write(f"liu_2026_{name}", d, [f"{stem}{i}" for i in range(1, 6)], list(range(1, 8)), list(covs.values()))


if __name__ == "__main__":
    main()
