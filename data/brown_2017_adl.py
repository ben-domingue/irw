#!/usr/bin/env python3
# Source: https://doi.org/10.1371/journal.pone.0178726
# DOI: 10.1371/journal.pone.0178726
# Brown, R. T., Komaiko, K. D., Shi, Y., Fung, K. Z., Boscardin, W. J., Au-Yeung, A., Tarasovsky, G., Jacob, R., & Steinman, M. A. (2017). Bringing functional status into a big data world: Validation of national Veterans Affairs functional status data. PLOS ONE, 12(6), e0178726. https://doi.org/10.1371/journal.pone.0178726
# Data: journal.pone.0178726.s004.xlsx
# License: CC BY 4.0 (stated in the article)
# Codebook: none
# 252 veterans. For 13 daily activities, 1 means that the person manages without help and 0 that help is needed.
# Each person was rated twice, 6 to 38 days apart: by a nurse at a clinic visit (rater "clinic record") and in a telephone interview (rater "interview").
# People who needed help were sampled more often. Schooling and race are not kept.
# Item text: not shipped -- the file has the names of the activities only.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "brown_2017_adl")
FILES = {
    'journal.pone.0178726.s004.xlsx': ('https://journals.plos.org/plosone/article/file?type=supplementary&id=10.1371/journal.pone.0178726.s004',
        '02f3d941aa9d7d534745598305153cb7cbf932773797fd85f882d27e7eaef62b'),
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
    d = pd.read_excel(raw('journal.pone.0178726.s004.xlsx'))
    assert len(d) == 252
    d["id"] = range(1, 253)
    d["cov_sex"] = d["Gender"].map({"F": "female", "M": "male"})
    low = {str(c).lower(): c for c in d.columns}
    names = ["bathing", "dressing", "toileting", "transferring", "feeding", "finance", "telephone", "shopping", "foodprep", "housework", "laundry", "transport", "medication"]
    long = pd.concat([pd.DataFrame({"id": d["id"], "item": n, "resp": d[low[f"{n}_indep_{tail}"]], "rater": who, "cov_sex": d["cov_sex"]}) for n in names for tail, who in (("survey", "interview"), ("cdw", "clinic record"))])
    long = long.dropna(subset=["resp"])
    long["resp"] = long["resp"].astype(int)
    long = long.sort_values(["id", "item", "rater"])
    assert not long.duplicated(["id", "item", "rater"]).any() and long["id"].nunique() == 252
    fails = [c for c in run_qc(long, permitted_values=[0, 1]) if c.status == "fail"]
    assert not fails, fails
    os.makedirs(OUT, exist_ok=True)
    long.to_csv(os.path.join(OUT, 'brown_2017_adl.csv'), index=False)
    print('brown_2017_adl:', long["id"].nunique(), "ids", long["item"].nunique(), "items", len(long), "rows")


if __name__ == "__main__":
    main()
