#!/usr/bin/env python3
# Source: https://doi.org/10.1371/journal.pone.0189850
# DOI: 10.1371/journal.pone.0189850
# Chuang, L. L., Chuang, Y. F., Hsu, M. J., Huang, Y. Z., Wong, A. M. K., & Chang, Y. J. (2018). Validity and reliability of the Traditional Chinese version of the Multidimensional Fatigue Inventory in general population. PLOS ONE, 13(5), e0189850. https://doi.org/10.1371/journal.pone.0189850
# Data: journal.pone.0189850.s003.xls
# License: CC BY 4.0 (stated in the article)
# Codebook: none
# 123 healthy adults. The fatigue questionnaire was answered twice, about a week apart (wave 1, 2). 99 is a missing answer; one 5 on a 1-3 item is dropped.
# SF-36: answers as given, so items run in both directions and have 2 to 6 answers. PSQI: the 14 items with answers 0-3 (sleep times and the questions for a bed partner are left out; item 0510, another reason for bad sleep, was answered by 26 people).
# Item text: not shipped -- published questionnaires (MFI-20, SF-36 Taiwan form, PSQI); the file has item numbers only.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "chuang_2018_mfi")
FILES = {
    'journal.pone.0189850.s003.xls': ('https://journals.plos.org/plosone/article/file?type=supplementary&id=10.1371/journal.pone.0189850.s003',
        '2330954d2c9193ffab9e50e04cf34846e58631a15231943edff352c228325c58'),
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
    d = pd.read_excel(raw('journal.pone.0189850.s003.xls'), sheet_name='123 MFI')
    assert len(d) == 123
    d["id"] = range(1, 124)
    x = pd.concat([d[["id"] + [f"{w}MFI{i:02d}" for i in range(1, 21)]].rename(columns=lambda c: c.lstrip("12") if "MFI" in c else c).assign(wave=w) for w in (1, 2)], ignore_index=True)
    write("chuang_2018_mfi_mfi20", x, [f"MFI{i:02d}" for i in range(1, 21)], [1, 2, 3, 4, 5], ["wave"])
    sf = [c for c in d.columns if re.fullmatch(r"SF\d\d[a-j]?", c)]
    assert len(sf) == 36
    top = lambda c: 3 if c.startswith("SF03") else 2 if c[:4] in ("SF04", "SF05") else 6 if c.startswith("SF09") else 5
    for c in sf:
        d[c] = d[c].where(d[c] <= top(c))
    write("chuang_2018_mfi_sf36", d, sf, [1, 2, 3, 4, 5, 6], [])
    ps = [f"05{i:02d}" for i in range(1, 11)] + ["06", "07", "08", "09"]
    write("chuang_2018_mfi_psqi", d, {c: "PSQI_" + c for c in ps}, [0, 1, 2, 3], [])


if __name__ == "__main__":
    main()
