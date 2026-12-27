#!/usr/bin/env python3
# Source: https://doi.org/10.1371/journal.pone.0274445
# DOI: 10.1371/journal.pone.0274445
# Yamada, K., Mibu, A., Kogo, S., Sullivan, M., & Nishigami, T. (2022). Reliability and validity of the Japanese version of Pain Disability Index. PLOS ONE, 17(9), e0274445. https://doi.org/10.1371/journal.pone.0274445
# Data: journal.pone.0274445.s007.csv, journal.pone.0274445.s008.csv, journal.pone.0274445.s009.csv
# License: CC BY 4.0 (stated in the article)
# Codebook: none
# 300 adults with chronic low back pain and 300 with chronic daily headache in Japan. How much pain disturbs seven areas of life, 0 (not at all) to 10 (total disability). The rows of the two item files match the scores in the third file, which gives age and sex.
# Item text: not shipped -- a published questionnaire (Pain Disability Index); the file has item numbers only.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "yamada_2022_pdi")
FILES = {
    'journal.pone.0274445.s007.csv': ('https://journals.plos.org/plosone/article/file?type=supplementary&id=10.1371/journal.pone.0274445.s007',
        '8bfedad20894d76dff3ea8bf45908fd6363f44761a4d45852d89206098d73886'),
    'journal.pone.0274445.s008.csv': ('https://journals.plos.org/plosone/article/file?type=supplementary&id=10.1371/journal.pone.0274445.s008',
        '631d1c18f07011d7be885cd2c8c0db8b1cfeb6562a8b1fd7581e1def178c2730'),
    'journal.pone.0274445.s009.csv': ('https://journals.plos.org/plosone/article/file?type=supplementary&id=10.1371/journal.pone.0274445.s009',
        'e11a93579b8aa7a32dc79f17063088655d0b2f11ead0054440e65d2aae188a63'),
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
    back, head, info = [pd.read_csv(raw(f)) for f in sorted(FILES)]
    items = [f"PDI{i}" for i in range(1, 8)]
    d = pd.concat([back.assign(cov_pain="low back pain"), head.assign(cov_pain="headache")], ignore_index=True)
    i = pd.concat([info[info["back"] == 1], info[info["head"] == 1]], ignore_index=True)
    assert len(d) == 600 and (d[items].sum(axis=1) == i["PDI"]).all()
    d["id"] = range(1, 601)
    d["cov_age"] = i["age"]
    d["cov_sex_code"] = i["sex"]
    write("yamada_2022_pdi", d, items, list(range(11)), ["cov_pain", "cov_age", "cov_sex_code"])


if __name__ == "__main__":
    main()
