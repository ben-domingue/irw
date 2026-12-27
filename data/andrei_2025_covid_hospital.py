#!/usr/bin/env python3
# Source: https://doi.org/10.1371/journal.pone.0332804
# DOI: 10.1371/journal.pone.0332804
# Andrei, N. Ș., Elena-Sabina, T., Silviu-Mihail, T., Ana-Iolanda, V., & Vladimir, P. (2025). Layers of exposure risk management measures for the prevention and control of infections of healthcare workers treating COVID-19 patients. PLOS ONE, 20(9), e0332804. https://doi.org/10.1371/journal.pone.0332804
# Data: journal.pone.0332804.s001.xls
# License: CC BY 4.0 (stated in the article)
# Codebook: none
# 1 to 5, higher is more often. Yes/no columns that stand among the items are left out. The second set was answered only by staff who took part in such procedures.
# 19 later rows that repeat the whole of an earlier row are dropped.
# Item text: not shipped -- the headings are short names; the questionnaire is adapted from the World Health Organization.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "andrei_2025_covid_hospital")
FILES = {
    'journal.pone.0332804.s001.xls': ('https://journals.plos.org/plosone/article/file?type=supplementary&id=10.1371/journal.pone.0332804.s001',
        '923293dbb57fc6ae13e039335672a8aba59e06a3410b7d4d53533bfccfff022d'),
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
    d = pd.read_excel(raw('journal.pone.0332804.s001.xls'), engine="xlrd", engine_kwargs={"ignore_workbook_corruption": True})
    def keep(a, b):
        """Columns from a to b that use the 1-5 scale."""
        c = d.columns[d.columns.get_loc(a):d.columns.get_loc(b) + 1]
        return [x for x in c if d[x].max() == 5]


    assert len(d) == 312
    items = sorted(set(keep("INTERACTION_GLOVES", "INTERACTION_SURFACES_DECONT")) | set(keep("AGP_GLOVES", "AGP_SURFACES_DECONT")) | set(keep("SUSPENTION_INTERACTION", "SUPPLY_REDUCED")))
    d = d[~(d.duplicated() & (d[items].nunique(axis=1) >= 3))].reset_index(drop=True)
    assert len(d) == 293
    d["id"] = range(1, 294)
    d["cov_age"] = d["AGE"]
    d["cov_gender_code"] = d["GENDER"]
    d["cov_staff_category"] = d["CATEGORY_STAFF"]
    covs = ['cov_age', 'cov_gender_code', 'cov_staff_category']
    write("andrei_2025_covid_hospital_contact", d, keep("INTERACTION_GLOVES", "INTERACTION_SURFACES_DECONT"), list(range(1, 6)), covs)
    write("andrei_2025_covid_hospital_agp", d, keep("AGP_GLOVES", "AGP_SURFACES_DECONT"), list(range(1, 6)), covs)
    write("andrei_2025_covid_hospital_measures", d, keep("SUSPENTION_INTERACTION", "SUPPLY_REDUCED"), list(range(1, 6)), covs)


if __name__ == "__main__":
    main()
