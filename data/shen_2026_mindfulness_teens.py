#!/usr/bin/env python3
# Source: https://doi.org/10.6084/m9.figshare.35099119
# DOI: 10.6084/m9.figshare.35099119
# Shen, Q., Cortazar-Enciondo, N., Zhang, Q., & Li, Q. (2026). De-identified datasets for the psychometric validation of the Chinese FFMQ-A-SF [Data set]. figshare. https://doi.org/10.6084/m9.figshare.35099119
# Data: SAMPLE2_459.sav, SAMPLE1_1557.sav
# License: CC BY 4.0 (stated in the deposit's DataCite record)
# Codebook: none
# Students in Chinese secondary schools, second sample of the deposit (459 people). Depression items are scored 0 to 2, academic self-efficacy 1 to 5, anxiety 0 to 3 (the 38 scored items; the seven unscored ones at the end are left out), mindfulness 0 to 4. The deposit stores all ten items of the Child and Adolescent Mindfulness Measure turned, so that a high value is high mindfulness; they are returned to the answer given (4 - x). Three values outside the ranges are dropped. The Five Facet Mindfulness Questionnaire, the subject of the deposit, is not built: items of three facets had been turned and it is not known which of the describing items. The codes of gender and family background are not explained and are not used.
# Item text: not shipped -- published scales whose owners reserve rights or give no grant; the file has item codes only.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "shen_2026_mindfulness_teens")
FILES = {
    'SAMPLE2_459.sav': ('https://ndownloader.figshare.com/files/71809774',
        'b1f8bd9e920337ba0fb06c7c4eb0b38402679c8096f9a76d7017c70a61a42de5'),
    'SAMPLE1_1557.sav': ('https://ndownloader.figshare.com/files/71809777',
        'c9043e4026323eb64c775c8fb0bbfc34c4b4203c72e7172316efe01227fc7e69'),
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
    d = pd.read_spss(raw([n for n in FILES if "SAMPLE2" in n][0]), convert_categoricals=False)
    d["id"] = range(1, len(d) + 1)
    d["cov_age"] = d["Age"]
    d["cov_grade"] = d["Grade"]
    covs = ["cov_age", "cov_grade"]
    d[[f"CAMM{i}" for i in range(1, 11)]] = 4 - d[[f"CAMM{i}" for i in range(1, 11)]].where(lambda v: v >= 0)
    write("shen_2026_teens_cdi", d, [f"CDI{i}" for i in range(1, 28)], [0, 1, 2], covs)
    write("shen_2026_teens_self_efficacy", d, [f"SEQC{i}" for i in range(1, 21)], [1, 2, 3, 4, 5], covs)
    write("shen_2026_teens_scas", d, [f"SCAS{i}" for i in range(1, 39)], [0, 1, 2, 3], covs)
    write("shen_2026_teens_camm", d, [f"CAMM{i}" for i in range(1, 11)], [0, 1, 2, 3, 4], covs)


if __name__ == "__main__":
    main()
