#!/usr/bin/env python3
# Source: https://doi.org/10.1371/journal.pone.0335738
# DOI: 10.1371/journal.pone.0335738
# Hamilton, H. M., Yarish, N. M., & Heron, K. E. (2025). Frequency and perceived influence of menopausal symptoms on training and performance in female endurance athletes. PLOS ONE, 20(12), e0335738. https://doi.org/10.1371/journal.pone.0335738
# Data: journal.pone.0335738.s001.xlsx
# License: CC BY 4.0 (stated in the article)
# Codebook: none
# 187 women of 40 to 60 in endurance sport. Menopause Rating Scale, 1 (none) to 5 (very severe), and how much each symptom affects training and performance, 1 (not affected) to 4 (strong negative effect). Women without a symptom have no answer on its effect. Weight gain is an extra symptom of the authors.
# Item text: not shipped -- a published questionnaire (Menopause Rating Scale); the file has short names only.
# PII: none in the file.
# id is the row position in the source file unless stated above; resp is as recorded unless stated above.

import hashlib
import os
import sys
import urllib.request

import pandas as pd
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from irw_validate._checks import run_qc  # noqa: E402

OUT = os.path.join(ROOT, "automated_finding", "irw_output")
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "hamilton_2025_menopause")
FILES = {
    'journal.pone.0335738.s001.xlsx': ('https://journals.plos.org/plosone/article/file?type=supplementary&id=10.1371/journal.pone.0335738.s001',
        'df0cb9d62ecaef9e47eb986f96ffedef99d7d036296443b20635ef4a84d41caa'),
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
    d = pd.read_excel(raw('journal.pone.0335738.s001.xlsx'))
    assert len(d) == 187
    d["id"] = range(1, 188)
    d["cov_age"] = d["Age_years"]
    d["cov_menopause"] = d["meno_status_1pre_2peri_3post"].map({1: "pre", 2: "peri", 3: "post"})
    covs = ["cov_age", "cov_menopause"]
    short = lambda c: re.split(r"_1n", str(c))[0].replace("hot_flushes", "hot_flashes")
    mrs = {c: short(c) for c in d.columns if str(c).startswith("MRS_")}
    eff = {k: {c: short(c) for c in d.columns if f"_{k}_1not_affected" in str(c)} for k in ("training", "performance")}
    assert len(mrs) == 11 and [len(v) for v in eff.values()] == [12, 12], [len(v) for v in eff.values()]
    write("hamilton_2025_menopause_mrs", d, mrs, [1, 2, 3, 4, 5], covs)
    for k, v in eff.items():
        write("hamilton_2025_menopause_" + k, d, v, [1, 2, 3, 4], covs)


if __name__ == "__main__":
    main()
