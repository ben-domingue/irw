#!/usr/bin/env python3
# Source: https://doi.org/10.1371/journal.pone.0174367
# DOI: 10.1371/journal.pone.0174367
# Dickinson, D. L., Drummond, S. P. A., & McElroy, T. (2017). The viability of an ecologically valid chronic sleep restriction and circadian timing protocol: An examination of sample attrition, compliance, and effectiveness at impacting sleepiness and mood. PLOS ONE, 12(3), e0174367. https://doi.org/10.1371/journal.pone.0174367
# Data: journal.pone.0174367.s002.xlsx
# License: CC BY 4.0 (stated in the article)
# Codebook: none
# 256 people who agreed to take part, from three blocks of the sheet: completed, dropped out, did not show up. Subject numbers repeat between blocks, so id is the row.
# People at risk of depression or with an anxiety score above 9 had been screened out, so high scores are rare.
# The scores in the file are used. The chronotype items have their own numbers of points (item 5 is 0, 2, 4 or 6). The two PHQ-2 questions are not built (fewer than three items).
# The columns for name and e-mail address have a heading but no entries.
# Item text: shipped for the GAD-7 (wording and answers in the file; free to use). Not shipped for the Epworth scale and the reduced morningness-eveningness questionnaire, published instruments with no grant found; the wording is in the file.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "dickinson_2017_sleep")
FILES = {
    'journal.pone.0174367.s002.xlsx': ('https://journals.plos.org/plosone/article/file?type=supplementary&id=10.1371/journal.pone.0174367.s002',
        '8edc1ad509bcdf9e6a2458dff8e2d8da2f2566f2a307b2c196d0dca17e54eff2'),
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
    d = pd.read_excel(raw('journal.pone.0174367.s002.xlsx'), sheet_name=0, header=None)
    assert d[[2, 3]].dropna(how="all").shape[0] == 6  # headings only: no name or address in the file
    d = d[d[4].isin(["Female", "Male"]) & pd.to_numeric(d[47], errors="coerce").notna()].reset_index(drop=True)
    assert len(d) == 256 and d[[2, 3]].isna().all(axis=None)
    d["id"] = range(1, 257)
    d["cov_age"] = d[13]
    d["cov_sex"] = d[4].str.lower()
    d["cov_status"] = d[14]
    covs = ["cov_age", "cov_sex", "cov_status"]
    write("dickinson_2017_sleep_gad7", d, {47: "GAD1", 48: "GAD2", 49: "GAD3", 51: "GAD4", 52: "GAD5", 53: "GAD6", 55: "GAD7"}, list(range(0, 4)), covs)
    write("dickinson_2017_sleep_epworth", d, {69 + i: f"ESS{i + 1}" for i in range(8)}, list(range(0, 4)), covs)
    write("dickinson_2017_sleep_rmeq", d, {58 + i: f"rMEQ{i + 1}" for i in range(5)}, list(range(0, 7)), covs)


if __name__ == "__main__":
    main()
