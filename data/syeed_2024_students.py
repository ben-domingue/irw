#!/usr/bin/env python3
# Source: https://doi.org/10.6084/m9.figshare.25771164
# DOI: 10.6084/m9.figshare.25771164
# Syeed, M., Rahman, A., Akter, L., Fatema, K., Khan, R. H., Rajual Karim, M., Shakhawat Hossain, M., & Uddin, M. F. (2024). MHP (Anxiety, Stress, Depression) Dataset of University Students [Data set]. figshare. https://doi.org/10.6084/m9.figshare.25771164
# Data: Processed.csv
# License: CC BY 4.0 (stated in the deposit's DataCite record)
# Codebook: https://ndownloader.figshare.com/files/46172355
# Stress answers run 0 to 4, anxiety and depression 0 to 3. The items ask about a semester. Stress items 4, 5, 7 and 8 are the positive ones. The university is not used.
# 3 later rows that repeat the whole of an earlier row are dropped.
# Item text: not shipped -- the column headings of the raw file have the wording, which rewords published scales for academic life; the Perceived Stress Scale is not free to copy.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "syeed_2024_students")
FILES = {
    'Processed.csv': ('https://ndownloader.figshare.com/files/46172346',
        '0a72bb3b7300b115f92af897608b9722e81de0b0f23473025e8bac078feed726'),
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
    d = pd.read_csv(raw('Processed.csv'))
    assert len(d) == 2028
    items = sorted(set([f"PSS{i}" for i in range(1, 11)]) | set([f"GAD{i}" for i in range(1, 8)]) | set([f"PHQ{i}" for i in range(1, 10)]))
    d = d[~(d.duplicated() & (d[items].nunique(axis=1) >= 3))].reset_index(drop=True)
    assert len(d) == 2025
    d["id"] = range(1, 2026)
    d["cov_age_band"] = d["Age"]
    d["cov_gender"] = d["Gender"]
    d["cov_field"] = d["Department"]
    d["cov_study_year"] = d["Academic_Year"]
    d["cov_cgpa"] = d["Current_CGPA"]
    d["cov_scholarship"] = d["waiver_or_scholarship"]
    covs = ['cov_age_band', 'cov_gender', 'cov_field', 'cov_study_year', 'cov_cgpa', 'cov_scholarship']
    write("syeed_2024_students_pss10", d, [f"PSS{i}" for i in range(1, 11)], list(range(0, 5)), covs)
    write("syeed_2024_students_gad7", d, [f"GAD{i}" for i in range(1, 8)], list(range(0, 4)), covs)
    write("syeed_2024_students_phq9", d, [f"PHQ{i}" for i in range(1, 10)], list(range(0, 4)), covs)


if __name__ == "__main__":
    main()
