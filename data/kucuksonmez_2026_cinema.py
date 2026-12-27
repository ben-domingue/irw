#!/usr/bin/env python3
# Source: https://figshare.com/articles/dataset/Cinema-Going_Behaviors_and_Motivations_of_Turkish_Young_People/30902513
# DOI: 10.6084/m9.figshare.30902513
# Küçüksönmez, N., Koçak, A., & Akçakaya, N. (2026). From cheap entertainment to expensive pleasure: Cinema-going habits and motivations of young people in Türkiye. PLOS ONE, 21(6), e0350548. https://doi.org/10.1371/journal.pone.0350548
# Data: Cinema-Going_Behaviors_and_Motivations_of_Turkish_Young_People_RawData.xlsx
# License: CC BY 4.0 (stated on the deposit)
# Codebook: none
# Answers are given as words in the file and are numbered 1 (least) to 5 (most). Items are named by question and part (S7_1).
# 2 later rows that repeat the whole of an earlier row are dropped.
# Item text: shipped (the column headings and the answers are the full Turkish wording). The motives scale was written for this study.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "kucuksonmez_2026_cinema")
FILES = {
    'Cinema-Going_Behaviors_and_Motivations_of_Turkish_Young_People_RawData.xlsx': ('https://ndownloader.figshare.com/files/60449315',
        '089a2692594fab6e7538d2d6b5691ec135a7bef8446a0a283791b7ff951422e8'),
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
    d = pd.read_excel(raw('Cinema-Going_Behaviors_and_Motivations_of_Turkish_Young_People_RawData.xlsx'))
    names = {}
    for c in d.columns:
        m = re.match(r"(S7|S9|S10|S12|S17)[-_.](\d+)(?=[-. ])", c)
        if m:
            names[c] = f"{m.group(1)}_{m.group(2)}"
    assert len(names) == len(set(names.values())) == 55, len(names)
    d = d.rename(columns=names)
    steps = [["Hiç tercih etmem", "Tercih etmem", "Ne tercih ederim, ne tercih etmem", "Biraz tercih ederim", "Çok tercih ederim"],
             ["Hiç", "Nadiren", "Arasıra", "Çoğu zaman", "Her zaman"], ["Hiç", "Nadiren", "Ara sıra", "Çoğu zaman", "Her zaman"],
             ["Hiç Katılmıyorum", "Katılmıyorum", "Ne Katılıyorum Ne Katılmıyorum", "Katılıyorum", "Tamamen Katılıyorum"]]
    number = {" ".join(w.split()).lower(): k for s in steps for k, w in enumerate(s, 1)}
    for c in names.values():
        text = d[c].dropna().astype(str).map(lambda v: " ".join(v.split()).lower())
        assert text.isin(number).all(), sorted(set(text) - set(number))
        d[c] = text.map(number)
    assert len(d) == 1183
    items = sorted(set([f"S7_{i}" for i in range(1, 21)]) | set([f"S9_{i}" for i in range(1, 8)]) | set([f"S10_{i}" for i in range(1, 6)]) | set([f"S12_{i}" for i in range(1, 5)]) | set([f"S17_{i}" for i in range(1, 20)]))
    d = d[~(d.drop(columns=['ID']).duplicated() & (d[items].nunique(axis=1) >= 3))].reset_index(drop=True)
    assert len(d) == 1181
    d["id"] = range(1, 1182)
    d["cov_age"] = d["AGE"]
    d["cov_sex"] = d["SEX"].map({"Kadın": "female", "Erkek": "male"})
    covs = ['cov_age', 'cov_sex']
    write("kucuksonmez_2026_cinema_genres", d, [f"S7_{i}" for i in range(1, 21)], list(range(1, 6)), covs)
    write("kucuksonmez_2026_cinema_influences", d, [f"S9_{i}" for i in range(1, 8)], list(range(1, 6)), covs)
    write("kucuksonmez_2026_cinema_reasons", d, [f"S10_{i}" for i in range(1, 6)], list(range(1, 6)), covs)
    write("kucuksonmez_2026_cinema_places", d, [f"S12_{i}" for i in range(1, 5)], list(range(1, 6)), covs)
    write("kucuksonmez_2026_cinema_motivation", d, [f"S17_{i}" for i in range(1, 20)], list(range(1, 6)), covs)


if __name__ == "__main__":
    main()
