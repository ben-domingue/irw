#!/usr/bin/env python3
# Source: https://osf.io/phfq3
# DOI: 10.1371/journal.pone.0253911 (paper; the OSF project osf.io/phfq3 has no DOI)
# Altenmüller, M. S., Lange, L. L., & Gollwitzer, M. (2020). When Research is Mesearch: How Researchers’ Motivation to Pursue a Topic Affects Laypeople’s Trust in Science [Data set]. OSF. https://osf.io/phfq3
# Data: study1.xlsx, study2.xlsx
# License: CC BY 4.0 (stated on the deposit)
# Codebook: Study Materials/Materials_german.pdf and Materials_english.pdf (wording without variable names)
# Two experiments: study 1 (a proposal on LGBTQ topics) and study 2 (a proposal on veganism); the proposal says that the researcher is or is not personally affected. cov_condition is the code in the file (M001, IV01), which the deposit does not spell out. Items asked in both studies keep the study 1 code (DV01 = V101, CV01 = KV01, CV02 = D001). The statement lists (credibility, attitudes to LGBTQ topics and to veganism, research on veganism) are not built: every statement correlates positively with the others although some are negatively worded, so the file stores some of them reversed, and nothing says which. Knowledge questions, times and access columns are not used.
# Item text: not shipped -- Materials_german.pdf has the wording, but the scoring scripts show that the item numbers do not follow its order.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "altenmuller_2020_mesearch")
FILES = {
    'study1.xlsx': ('https://osf.io/download/pm3ca/',
        '2c6b85330edbf47f5a1545a98a4436e321b096eac14a425f5a72da1109455df4'),
    'study2.xlsx': ('https://osf.io/download/3ycmp/',
        '78ce8c21fbeb447cb22ae5b627cd64c9ba5224f16340fca63bdab74421c5d346'),
}


def raw(name):
    """Download once, check the sha256, return the local path."""
    url, sha = FILES[name]
    os.makedirs(CACHE, exist_ok=True)
    path = os.path.join(CACHE, name)
    if not os.path.exists(path):
        req = urllib.request.Request(url, headers={"User-Agent": "irw-pipeline/1.0"})
        with urllib.request.urlopen(req, timeout=1200) as r:
            body = r.read()
        assert hashlib.sha256(body).hexdigest() == sha, name + " changed at the source"
        with open(path, "wb") as fh:
            fh.write(body)
    with open(path, "rb") as fh:
        assert hashlib.sha256(fh.read()).hexdigest() == sha, name + " changed at the source"
    return path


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
    a, b = pd.read_excel(raw("study1.xlsx")), pd.read_excel(raw("study2.xlsx"))
    num = lambda p, n: [f"{p}_{i:02d}" for i in range(1, n + 1)]
    b = b.rename(columns=dict(zip(num("DV01", 14) + num("CV01", 10) + num("CV02", 5), num("V101", 14) + num("KV01", 10) + num("D001", 5))))
    a["id"], b["id"] = range(1, len(a) + 1), range(len(a) + 1, len(a) + len(b) + 1)
    a["cov_study"], b["cov_study"] = 1, 2
    a["cov_condition"], b["cov_condition"] = a["M001"], b["IV01"]
    a["cov_gender"], b["cov_gender"] = a["E001"], b["CV05"]
    for d in (a, b):
        d["cov_gender"] = d["cov_gender"].map({1: "female", 2: "male", 3: "other"})
    both = pd.concat([a, b], ignore_index=True)
    r, covs = [1, 2, 3, 4, 5, 6], ["cov_study", "cov_condition", "cov_gender"]
    write("altenmuller_2020_trustworthiness", both, num("V101", 14), r, covs)
    write("altenmuller_2020_scientist_stereotypes", both, num("KV01", 10), r, covs)
    write("altenmuller_2020_science_contact", both, num("D001", 5), [1, 2, 3, 4, 5], covs)


if __name__ == "__main__":
    main()
