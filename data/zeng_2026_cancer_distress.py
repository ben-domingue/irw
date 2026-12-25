#!/usr/bin/env python3
# Source: https://journals.plos.org/plosone/article?id=10.1371/journal.pone.0358366
# DOI: 10.1371/journal.pone.0358366
# Paper: Zeng, Lu, Zhao, Gong, Mao, Wei, et al. (2026), PLOS ONE 21(9), e0358366.
# Data: journal.pone.0358366.s002.xlsx
# License: CC BY 4.0 (stated on the article page; the data file is the article's own supporting information)
# Codebook: none
# Women with breast or gynecologic cancer in China, 413 people.
#   phq9  the nine Patient Health Questionnaire items, 0-3
#   gad7  the seven Generalized Anxiety Disorder items, 0-3
# item is phq or gad plus the question number that opens the source header.
# Left out: the illness uncertainty and coping scales, which were reverse-coded before deposit without saying which items; the
#   social support scale, which mixes answer formats; and background columns deposited as numbers without a key.
# Item text: not shipped -- the headers are the authors' English rendering of the Chinese forms, not the wording administered.
# PII: none in the file; ethnicity and occupation are not carried over.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "zeng_2026_cancer_distress")
FILES = {
    "journal.pone.0358366.s002.xlsx": ("https://journals.plos.org/plosone/article/file?type=supplementary&id=10.1371/journal.pone.0358366.s002",
        "9e1d9e88967fa385508915da99b0e2dbe92c40311512fa00c9f7a10313e7dbae"),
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
    d = pd.read_excel(raw("journal.pone.0358366.s002.xlsx"))
    assert len(d) == 413, d.shape
    d["id"] = range(1, len(d) + 1)
    d["cov_age"] = pd.to_numeric(d["@1.Age"], errors="coerce").astype("Int64")
    head = [str(c) for c in d.columns]
    assert head[17].startswith("@1. Little interest") and head[25].startswith("@9. ")
    assert head[28].startswith("@1. Feeling nervous") and head[34].startswith("@7. ")
    phq = {d.columns[17 + i]: f"phq{i + 1}" for i in range(9)}
    gad = {d.columns[28 + i]: f"gad{i + 1}" for i in range(7)}
    assert all(str(c).startswith(f"@{v[3:]}. ") for m in (phq, gad) for c, v in m.items())
    write("zeng_2026_cancer_phq9", d, phq, [0, 1, 2, 3], ["cov_age"])
    write("zeng_2026_cancer_gad7", d, gad, [0, 1, 2, 3], ["cov_age"])


if __name__ == "__main__":
    main()
