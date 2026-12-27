#!/usr/bin/env python3
# Source: https://zenodo.org/records/18678573
# DOI: 10.5281/zenodo.18678573
# Kaya, N., & Yılmaz Bingöl, T. (2026). Unpacking the Link Between Digital Addiction and Cognitive Flexibility: The Intervening Mechanism of Self-Control [Data set]. Zenodo. https://doi.org/10.5281/zenodo.18678573
# Data: Anonymized_Data.xlsx
# License: CC BY 4.0 (stated on the deposit)
# Codebook: none
# 206 adults in Turkey. The headings are the numbered questions; the numbering restarts for each scale, and the items are coded DA, CF and SC plus that number.
# Digital addiction, 19 items: 1 strongly disagree, 2 disagree, 3 undecided, 4 agree, 5 completely agree. Self-control, 25 items: the same with "neither" in the middle.
# Cognitive flexibility, 12 items: 1 strongly disagree, 2 disagree, 3 partly disagree, 4 partly agree, 5 agree, 6 strongly agree. The file has the words; the numbers are ours.
# Some items are worded the other way round and are stored as answered. The free-text field of study is not used.
# Item text: not shipped -- the headings carry the Turkish wording, but these are published scales with no grant found and the deposit does not name them.
# PII: the columns for name, e-mail and time exist and are empty.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "kaya_2026_digital")
FILES = {
    'Anonymized_Data.xlsx': ('https://zenodo.org/api/records/18678573/files/Anonymized%20Data.xlsx/content',
        'b88a798a133b5e5598c7ba299c31f0371cd3a5b0826eda1967006dad4fd7ec31'),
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
    d = pd.read_excel(raw("Anonymized_Data.xlsx"))
    d.columns = [str(c).strip() for c in d.columns]
    assert len(d) == 206
    assert d[[c for c in d.columns if "Soyad" in c or "E-Mail" in c]].isna().all().all()
    d["id"] = range(1, 207)
    d["cov_gender"] = d["Cinsiyetiniz:"].map({"Kadın": "female", "Erkek": "male"})
    d["cov_age"] = d["Yaşınız:"].astype(str)
    d["cov_education"] = d["Eğitim Durumunuz:"].astype(str)
    covs = ["cov_gender", "cov_age", "cov_education"]
    five = {"Kesinlikle katılmıyorum": 1, "Katılmıyorum": 2, "Kararsızım": 3, "Ne katılıyorum ne de katılmıyorum": 3, "Katılıyorum": 4, "Tamamen katılıyorum": 5}
    six = {"Kesinlikle katılmıyorum": 1, "Katılmıyorum": 2, "Kısmen katılmıyorum": 3, "Kısmen katılıyorum": 4, "Katılıyorum": 5, "Kesinlikle katılıyorum": 6}
    start = 7
    for name, code, n, words in (("addiction", "DA", 19, five), ("flexibility", "CF", 12, six), ("self_control", "SC", 25, five)):
        heads = list(d.columns[start:start + n])
        assert [int(h.split(".")[0]) for h in heads] == list(range(1, n + 1))
        assert set(d[heads].stack().dropna().str.strip()) <= set(words)
        x = d[["id"] + covs].copy()
        for i, h in enumerate(heads, 1):
            x[f"{code}{i}"] = d[h].str.strip().map(words)
        write("kaya_2026_digital_" + name if name == "addiction" else "kaya_2026_" + name, x, [f"{code}{i}" for i in range(1, n + 1)], sorted(set(words.values())), covs)
        start += n


if __name__ == "__main__":
    main()
