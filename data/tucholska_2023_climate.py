#!/usr/bin/env python3
# Source: https://doi.org/10.57903/UJ/PNWSTH
# DOI: 10.57903/UJ/PNWSTH
# Tucholska, K., Gulla, B., & Ziernicka-Wojtaszek, A. (2023). Climate change beliefs, emotions and pro-environmental behaviors among adults: The role of core personality traits and the time perspective - raw data [Data set]. Jagiellonian University Repository (RODBUK). https://doi.org/10.57903/UJ/PNWSTH
# Data: Dataset_PLOSOne.xlsx
# License: CC BY 4.0 (CC BY 4.0 on the Jagiellonian University Repository (RODBUK) record)
# Codebook: sheet Codes of the data file
# Polish adults, 333 people. Big Five Inventory short form (15, 1-7), Zimbardo Time Perspective short form (14, 1-5), Climate Change Anxiety Scale (22, 1-5), fifteen feelings about climate change (1-5) and a 15-question knowledge test scored 0/1.
# The sheet has an empty column called BFI 15 and an unexplained column BFI 152 on 1-5; the filled 1-7 column called "BFI 15 " is used.
# Item text: not shipped; the file has scale names and item numbers, and the emotion words without the question.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "tucholska_2023_climate")
FILES = {
    "Dataset_PLOSOne.xlsx": ("https://uj.rodbuk.pl/api/access/datafile/418?format=original",
        "674654682e1ed0bac26948d339d79ec4169e4bb8a2247a75fe92e27822ec821d"),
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


def write(table, wide, items, allowed, covs, undo=(), top=None, floor=100):
    """Melt `items` ({source column: item code}) and write one IRW table.

    `undo` lists item codes the deposit had reverse-coded; they are returned to the answer given (top - x).
    """
    items = items if isinstance(items, dict) else {c: c for c in items}
    x = wide[list(items) + covs].rename(columns=items).copy()
    x.insert(0, "id", wide["id"])
    long = x.melt(id_vars=["id"] + covs, value_vars=list(dict.fromkeys(items.values())), var_name="item", value_name="resp")
    long["resp"] = pd.to_numeric(long["resp"], errors="coerce")
    long = long.dropna(subset=["resp"])
    bad = ~long["resp"].isin(allowed)
    if bad.any():
        print(table, "dropped", int(bad.sum()), "cells outside the scale:", sorted(long.loc[bad, "resp"].unique())[:8])
    long = long[~bad]
    long["resp"] = long["resp"].astype(int)
    if undo:
        assert set(undo) <= set(long["item"])
        long["resp"] = long["resp"].where(~long["item"].isin(undo), top - long["resp"])
    key = ["id", "item"] + (["wave"] if "wave" in covs else [])
    long = long[["id", "item", "resp"] + covs].sort_values(key)
    assert not long.duplicated(key).any()
    assert long["id"].nunique() >= floor and long["item"].nunique() == len(set(items.values()))
    fails = [c for c in run_qc(long, permitted_values=allowed) if c.status == "fail"]
    assert not fails, fails
    os.makedirs(OUT, exist_ok=True)
    long.to_csv(os.path.join(OUT, table + ".csv"), index=False)
    print(f"{table}: {long['id'].nunique()} ids, {long['item'].nunique()} items, {len(long)} rows")


def main():
    s = pd.read_excel(raw("Dataset_PLOSOne.xlsx"), sheet_name=0, header=None)
    names = s.iloc[1].astype(str)
    d = s.iloc[2:].reset_index(drop=True).copy()
    d = d.loc[:, d.notna().any()]
    d.columns = [names[c].strip() for c in d.columns]
    d = d.loc[:, ~d.columns.duplicated()].copy()
    assert len(d) == 333
    d["id"] = range(1, 334)
    for c, k in (("Sex", "cov_sex"), ("Age", "cov_age"), ("Education", "cov_education"), ("Residence", "cov_residence")):
        d[k] = pd.to_numeric(d[c], errors="coerce")
    covs = ["cov_sex", "cov_age", "cov_education", "cov_residence"]
    write("tucholska_2023_bfi", d, {f"BFI {i}": f"BFI_{i}" for i in range(1, 16)}, [1, 2, 3, 4, 5, 6, 7], covs)
    write("tucholska_2023_ztpi", d, {f"ZTPI {i}": f"ZTPI_{i}" for i in range(1, 15)}, [1, 2, 3, 4, 5], covs)
    write("tucholska_2023_climate_anxiety", d, {f"CCA {i}": f"CCA_{i}" for i in range(1, 23)}, [1, 2, 3, 4, 5], covs)
    emo = ["Sad", "Depressed", "Angry", "Powerless", "Scared", "Worried", "Mobilized", "Indifferent", "Anxious", "Helpless", "Tense", "Concerned", "Hopeless", "Full of energy", "Calm"]
    write("tucholska_2023_climate_emotions", d, {e: e.replace(" ", "_") for e in emo}, [1, 2, 3, 4, 5], covs)
    write("tucholska_2023_climate_knowledge", d, {f"Test {i}": f"Test_{i}" for i in range(1, 16)}, [0, 1], covs)


if __name__ == "__main__":
    main()
