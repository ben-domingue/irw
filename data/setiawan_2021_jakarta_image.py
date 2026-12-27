#!/usr/bin/env python3
# Source: https://doi.org/10.6084/m9.figshare.14892381
# DOI: 10.6084/m9.figshare.14892381
# Setiawan, C., Meivitawanli, B., Arrieta-Paredes, M., Morrison, A. M., & Coca-Stefaniak, J. A. (2021). Friendly Locals and Clean Streets?—Evaluating Jakarta’s Destination Brand Image. Sustainability, 13(13), 7434. https://doi.org/10.3390/su13137434
# Data: Questionnaire_Data_SPSS.xlsx
# License: CC0 1.0 (stated on the deposit)
# Codebook: none
# 311 international visitors to Jakarta in 2015. The column headings are the attributes rated, so the heading is the item.
# Cognitive image: 38 attributes from "Easy access to the area" to "Great golf facilities", 1-5. Affective image: four feelings, 1-7.
# Two headings repeat ("Native Indonesian culture" and "cultures", nightlife twice); both columns are kept, they hold different answers.
# Overall impression and the two intention questions are single questions and are not used. Nationality, occupation, spending and country and region codes are not used.
# The deposit does not say what the ends of the scales mean.
# Item text: not shipped as a table -- the item is the heading, a short attribute name.
# PII: the columns First Name, Last Name and Email exist and are empty.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "setiawan_2021_jakarta_image")
FILES = {
    'Questionnaire_Data_SPSS.xlsx': ('https://ndownloader.figshare.com/files/28675116',
        'ea56718e63f3dd170c3bb2ed7f2ad69579ac104183822ca0c508311bfa9312d9'),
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
    d = pd.read_excel(raw("Questionnaire_Data_SPSS.xlsx"), sheet_name="All Data")
    assert len(d) == 311
    assert d[["First Name", "Last Name", "Email"]].isna().all().all()
    d["id"] = range(1, 312)
    d["cov_age"] = pd.to_numeric(d["Age"], errors="coerce")
    d["cov_gender"] = d["Gender"].str.strip().str.lower()
    covs = ["cov_age", "cov_gender"]
    heads = list(d.columns)
    first, last = heads.index("Easy access to the area"), heads.index("Great golf facilities")
    cognitive = {c: c.strip() for c in heads[first:last + 1]}
    assert len(cognitive) == 38
    write("setiawan_2021_jakarta_cognitive", d, cognitive, [1, 2, 3, 4, 5], covs)
    write("setiawan_2021_jakarta_affective", d, ["Pleasing", "Arousing", "Relaxing", "Exciting"], [1, 2, 3, 4, 5, 6, 7], covs)


if __name__ == "__main__":
    main()
