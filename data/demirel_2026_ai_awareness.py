#!/usr/bin/env python3
# Source: https://zenodo.org/records/18617769
# DOI: 10.5281/zenodo.18617769
# Demirel, A., & Yılmaz Demirel, Ö. (2026). Validity And Reliability Study of The Artificial Intelligence Awareness Scale For Ages 13-18 [Data set]. Zenodo. https://doi.org/10.5281/zenodo.18617769
# Data: data.xlsx
# License: CC BY 4.0 (stated on the deposit)
# Codebook: the headings give the wording
# 122 pupils aged 13 to 18. Item codes are item and the number at the start of the heading. The five agreement words are 1 strongly disagree to 5 strongly agree. Occupations of parents are not carried over.
# Item text: shipped (headings; Turkish, English by IRW)
# PII: none in the file.
# id is the row position in the source file unless stated above; resp is as recorded unless stated above.

import hashlib
import os
import re
import sys
import urllib.request

import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from irw_validate._checks import run_qc  # noqa: E402

OUT = os.path.join(ROOT, "automated_finding", "irw_output")
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "demirel_2026_ai_awareness")
FILES = {
    'data.xlsx': ('https://zenodo.org/api/records/18617769/files/13-18%20Ya%C5%9F%20%C3%87ocuklara%20Y%C3%B6nelik%20Yapay%20Zeka%20Fak%C4%B1ndal%C4%B1k%20%C3%96l%C3%A7e%C4%9Fi%20(Yan%C4%B1tlar).xlsx/content',
        'ada6510f03146baae15bfad72a6420cd55eebddf6b1baef088e1d629bb17ebf9'),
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
    d = pd.read_excel(raw("data.xlsx"))
    assert len(d) == 122
    d["id"] = range(1, 123)
    items = {c: "item" + re.match(r"(\d+)\.", c)[1] for c in d.columns if re.match(r"\d+\.", c)}
    assert list(items.values()) == [f"item{i}" for i in range(1, 27)]
    words = {"kesinlikle katılmıyorum": 1, "katılmıyorum": 2, "kararsızım": 3, "katılıyorum": 4, "kesinlikle katılıyorum": 5}
    for c in items:
        x = d[c].str.strip().str.lower().map(words)
        assert x.notna().all()
        d[c] = x
    d["cov_gender"] = d["Cinsiyetiniz"].map({"Kız": "female", "Erkek": "male"})
    d["cov_age"] = d["Yaşınız"]
    d["cov_school_type"] = d["Öğrenim gördüğünüz okul türü"].str.strip().map({"Devlet okulu": "public", "Özel okul": "private"})
    write("demirel_2026_ai_awareness", d, items, [1, 2, 3, 4, 5], ["cov_gender", "cov_age", "cov_school_type"])


if __name__ == "__main__":
    main()
