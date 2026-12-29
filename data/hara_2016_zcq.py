#!/usr/bin/env python3
# Source: https://doi.org/10.1371/journal.pone.0160183
# DOI: 10.1371/journal.pone.0160183
# Hara, N., Matsudaira, K., Masuda, K., Tohnosu, J., Takeshita, K., Kobayashi, A., Murakami, M., Kawamura, N., Yamakawa, K., Terayama, S., Ogihara, S., Shiono, H., Morii, J., Hayakawa, K., Kato, S., Nakamura, K., Oka, H., Sawada, T., Inuzuka, K., & Kikuchi, N. (2016). Psychometric Assessment of the Japanese Version of the Zurich Claudication Questionnaire (ZCQ): Reliability and Validity. PLOS ONE, 11(7), e0160183. https://doi.org/10.1371/journal.pone.0160183
# Data: journal.pone.0160183.s001.xls
# License: CC BY 4.0 (stated in the article)
# Codebook: none
# 180 patients with lumbar spinal stenosis; symptoms and function before surgery, satisfaction 3 months after it (135 patients). Higher scores are worse. The file has totals only for the other scales.
# Item text: not shipped -- a published questionnaire (Zurich Claudication Questionnaire, Japanese version); the file has item codes only.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "hara_2016_zcq")
FILES = {
    'journal.pone.0160183.s001.xls': ('https://journals.plos.org/plosone/article/file?type=supplementary&id=10.1371/journal.pone.0160183.s001',
        '2fd3ce5b3534e13255e91edf6d7ff9100302ae1fe52c99ec0ec12508a18cf5b9'),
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
    d = pd.read_excel(raw('journal.pone.0160183.s001.xls'), sheet_name='Table1_background')
    f = raw(list(FILES)[0])
    d["cov_sex"] = d["Sex"].str.lower()
    d["cov_age"] = d["age"]
    d = d[["ID", "cov_sex", "cov_age"]].dropna(subset=["ID"])
    assert d["ID"].is_unique
    for name, sheet, top, n in (("symptom", "Cronbach-α_symptom", 5, 7), ("function", "Cronbach-α_function", 4, 5), ("satisfaction", "Cronbach-α_satisfuction", 4, 6)):
        x = pd.read_excel(f, sheet_name=sheet)
        assert x.shape[1] == n + 1 and x["ID"].is_unique
        items = list(x.columns[1:])
        x = x.merge(d, on="ID", how="left").rename(columns={"ID": "id"})
        write("hara_2016_zcq_" + name, x, items, list(range(1, top + 1)), ["cov_sex", "cov_age"])


if __name__ == "__main__":
    main()
