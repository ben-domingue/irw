#!/usr/bin/env python3
# Source: https://doi.org/10.1371/journal.pone.0337518
# DOI: 10.1371/journal.pone.0337518
# Li, M., Liang, L., Chen, X., Zhu, Z., Fang, C., & Zhou, R. (2025). Bridging knowledge gaps: An observational study on HPV awareness and misconceptions among young adults in China. PLOS ONE, 20(12), e0337518. https://doi.org/10.1371/journal.pone.0337518
# Data: journal.pone.0337518.s003.xlsx
# License: CC BY 4.0 (stated in the article)
# Codebook: none
# 250 people aged 18 and over in China. The questions on knowledge, on use of social media and on the vaccine are not built (no key, or single questions).
# Item text: not shipped -- the file has question numbers only.
# PII: none in the file.
# id is the row position in the source file unless stated above; resp is as recorded unless stated above.

import hashlib
import os
import re
import sys
import urllib.request

import pandas as pd
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from irw_validate._checks import run_qc  # noqa: E402

OUT = os.path.join(ROOT, "automated_finding", "irw_output")
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "li_2025_hpv")
FILES = {
    'journal.pone.0337518.s003.xlsx': ('https://journals.plos.org/plosone/article/file?type=supplementary&id=10.1371/journal.pone.0337518.s003',
        'c7782c14be93590abbb6acf8e7b3db4646731218757d24584b3b859016c64e8b'),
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
    d = pd.read_excel(raw('journal.pone.0337518.s003.xlsx'))
    assert len(d) == 250
    d["id"] = range(1, 251)
    d["cov_sex"] = d["Sex"]
    d["cov_education"] = d["Education_level"]
    def words(c, m):
        x = d[c].astype("string").str.strip().str.lower().map(m)
        assert x.notna().sum() == d[c].notna().sum(), c
        return x
    hbm = [c for c in d.columns if re.fullmatch(r"Q1[2-6][A-D]", str(c))]
    trust = [c for c in d.columns if re.fullmatch(r"Q11[A-D]", str(c))]
    assert len(hbm) == 18 and len(trust) == 4
    for c in hbm:
        d[c] = words(c, {"strongly disagree": 1, "disagree": 2, "neutral": 3, "agree": 4, "strongly agree": 5})
    for c in trust:
        d[c] = words(c, {"strongly untrustful": 1, "untrustful": 2, "neutral": 3, "trustful": 4, "strongly trustful": 5})
    write("li_2025_hpv_beliefs", d, hbm, [1, 2, 3, 4, 5], ["cov_sex", "cov_education"])
    write("li_2025_hpv_trust", d, trust, [1, 2, 3, 4, 5], ["cov_sex", "cov_education"])


if __name__ == "__main__":
    main()
