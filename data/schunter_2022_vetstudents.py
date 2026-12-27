#!/usr/bin/env python3
# Source: https://doi.org/10.1371/journal.pone.0270912
# DOI: 10.1371/journal.pone.0270912
# Schunter, N., Glaesmer, H., Lucht, L., & Bahramsoltani, M. (2022). Depression, suicidal ideation and suicide risk in German veterinary medical students compared to the German general population. PLOS ONE, 17(8), e0270912. https://doi.org/10.1371/journal.pone.0270912
# Data: journal.pone.0270912.s002.sav
# License: CC BY 4.0 (stated in the article)
# Codebook: none
# 913 students. The general population samples of the article are not in the file.
# Suicidal Behaviors Questionnaire: the scored columns are used (s_attemp, s_freq, s_threa, s_likeli). The fourth had been stretched to 0-7 (steps of 7/6); it is put back to the 0-6 of the scale.
# Item text: shipped for the PHQ-9 (English wording and answers are in the SPSS labels; free to use). Not shipped for the SBQ-R, a published instrument with no grant found; its wording is in the SPSS labels.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "schunter_2022_vetstudents")
FILES = {
    'journal.pone.0270912.s002.sav': ('https://journals.plos.org/plosone/article/file?type=supplementary&id=10.1371/journal.pone.0270912.s002',
        '23e279912755bbf6394c45a78fce747b2e1d5305e33830b59d9bb2fb71ca9074'),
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
    d = pd.read_spss(raw('journal.pone.0270912.s002.sav'), convert_categoricals=False)
    assert len(d) == 913
    d["id"] = range(1, 914)
    d["cov_sex"] = d["sex"].map({1: "male", 2: "female", 3: "diverse"})
    likely = d["s_likeli"] * 6 / 7
    assert ((likely - likely.round()).abs().dropna() < 1e-6).all()
    d["s_likeli"] = likely.round()
    write("schunter_2022_vetstudents_phq9", d, [f"phq0{i}u" for i in range(1, 10)], [0, 1, 2, 3], ["cov_sex"])
    write("schunter_2022_vetstudents_sbqr", d, ["s_attemp", "s_freq", "s_threa", "s_likeli"], list(range(0, 7)), ["cov_sex"])


if __name__ == "__main__":
    main()
