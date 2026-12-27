#!/usr/bin/env python3
# Source: https://doi.org/10.1371/journal.pone.0228852
# DOI: 10.1371/journal.pone.0228852
# Murakami, I., Murakami, K., Hashimoto, M., Tanaka, M., Ito, H., Fujii, T., Torii, M., Ikeda, K., Kuwabara, A., Tanaka, K., Yoshida, A., Akizuki, S., Nakashima, R., Yoshifuji, H., Ohmura, K., Usui, T., Morita, S., & Mimori, T. (2020). Intake frequency of vegetables or seafoods negatively correlates with disease activity of rheumatoid arthritis. PLOS ONE, 15(2), e0228852. https://doi.org/10.1371/journal.pone.0228852
# Data: journal.pone.0228852.s001.xlsx
# License: CC BY 4.0 (stated in the article)
# Codebook: none
# 441 patients with rheumatoid arthritis (KURAMA cohort, 2015). How often they eat 22 foods, in eight steps, 1 to 8. Medical measures are not kept.
# A second article on the same cohort (10.1371/journal.pone.0255526) has 20 of these questions for 267 patients, most of them the same people, and is not built.
# Item text: not shipped -- the file has the names of the foods only.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "murakami_2020_foodfreq")
FILES = {
    'journal.pone.0228852.s001.xlsx': ('https://journals.plos.org/plosone/article/file?type=supplementary&id=10.1371/journal.pone.0228852.s001',
        '2a521fc883c65c007012d8e44c325242556c20f0bf7c2240982556642464a6af'),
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
    d = pd.read_excel(raw('journal.pone.0228852.s001.xlsx'))
    assert len(d) == 441
    d["id"] = range(1, 442)
    d["cov_age"] = d["Age, years"]
    d["cov_sex"] = d["Sex"].map({"F": "female", "M": "male"})
    items = list(d.loc[:, "Meat":"Fish paste"].columns)
    assert len(items) == 22
    write("murakami_2020_foodfreq", d, items, list(range(1, 9)), ["cov_age", "cov_sex"])


if __name__ == "__main__":
    main()
