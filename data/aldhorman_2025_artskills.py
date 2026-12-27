#!/usr/bin/env python3
# Source: https://doi.org/10.1371/journal.pone.0329483
# DOI: 10.1371/journal.pone.0329483
# Aldhorman, G. A. A. (2025). The relationship between artistic skills and academic engagement among artistically gifted non-specialist university students. PLOS ONE, 20(9), e0329483. https://doi.org/10.1371/journal.pone.0329483
# Data: journal.pone.0329483.s003.xlsx
# License: CC BY 4.0 (stated in the article)
# Codebook: none
# 102 university students gifted in art. Items 1 to 17 are on artistic skills, 18 to 30 on engagement with their studies. The time stamp and the open question are not kept.
# Item text: shipped in Arabic for the artistic skills (column headings), with the English of Table 3 of the article. Not shipped for engagement: several items follow the Utrecht Work Engagement Scale for students, a published instrument with no grant found.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "aldhorman_2025_artskills")
FILES = {
    'journal.pone.0329483.s003.xlsx': ('https://journals.plos.org/plosone/article/file?type=supplementary&id=10.1371/journal.pone.0329483.s003',
        '5960b387038fd01b5ef3f4bdc57c54fcfad1c57c971304af5ba8ac6b858be258'),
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
    d = pd.read_excel(raw('journal.pone.0329483.s003.xlsx'))
    assert len(d) == 102
    cols = [str(c) for c in d.columns]
    assert "لدي معرفة بتطور الفن" in cols[4] and "أدرك الأبعاد" in cols[20] and "أشعر بالحيوية" in cols[21] and "بشكل مكثف" in cols[33]
    d.columns = cols
    d["id"] = range(1, 103)
    write("aldhorman_2025_artskills", d, {cols[3 + i]: f"item_{i}" for i in range(1, 18)}, [1, 2, 3, 4, 5], [])
    write("aldhorman_2025_artskills_engagement", d, {cols[3 + i]: f"item_{i}" for i in range(18, 31)}, [1, 2, 3, 4, 5], [])


if __name__ == "__main__":
    main()
