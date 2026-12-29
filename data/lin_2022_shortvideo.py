#!/usr/bin/env python3
# Source: https://doi.org/10.1371/journal.pone.0265090
# DOI: 10.1371/journal.pone.0265090
# Lin, B., Chen, Y., & Zhang, L. (2022). Research on the factors influencing the re-purchase intention on short video platforms: A case of China. PLOS ONE, 17(3), e0265090. https://doi.org/10.1371/journal.pone.0265090
# Data: journal.pone.0265090.s002.sav
# License: CC BY 4.0 (stated in the article)
# Codebook: https://journals.plos.org/plosone/article/file?type=supplementary&id=10.1371/journal.pone.0265090.s001
# 199 users. The variable labels of Q9 to Q26 give the item codes used here; the constructs follow the article's hypotheses in order. Value labels: 1 strongly disagree to 5 strongly agree (in Chinese).
# Item text: shipped for value, satisfaction, loyalty and repurchase (article Table 1). Not shipped for content and experience: Table 1 gives IMV1-3 and UE1-3 in another order than the S1 questionnaire and the data columns.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "lin_2022_shortvideo")
FILES = {
    'journal.pone.0265090.s002.sav': ('https://journals.plos.org/plosone/article/file?type=supplementary&id=10.1371/journal.pone.0265090.s002',
        'c897f4153a8b8ea5eef987d4fb79f0c85604228ce7cfba7c426335f4a1157c07'),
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
    d = pd.read_spss(raw('journal.pone.0265090.s002.sav'), convert_categoricals=False)
    d = d.rename(columns=dict(zip([f"Q{i}" for i in range(9, 27)], [f"{p}{i}" for p in ("IMV", "UE", "CPV", "CS", "CL", "RI") for i in (1, 2, 3)])))
    assert len(d) == 199
    d["id"] = range(1, 200)
    scales = {
        'content': [f"IMV{i}" for i in range(1, 4)],
        'experience': [f"UE{i}" for i in range(1, 4)],
        'value': [f"CPV{i}" for i in range(1, 4)],
        'satisfaction': [f"CS{i}" for i in range(1, 4)],
        'loyalty': [f"CL{i}" for i in range(1, 4)],
        'repurchase': [f"RI{i}" for i in range(1, 4)],
    }
    every = [c for v in scales.values() for c in v]
    covs = []
    for name, items in scales.items():
        write("lin_2022_shortvideo_" + name, d, items, list(range(1, 6)), covs)


if __name__ == "__main__":
    main()
