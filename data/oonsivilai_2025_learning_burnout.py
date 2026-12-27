#!/usr/bin/env python3
# Source: https://zenodo.org/records/15479507
# DOI: 10.5281/zenodo.15479507
# Oonsivilai, M., Jirasophin, L., & Tajaroensuk, M. (2025). Manuscript dataset - The Survey of Learning Burnout among Students at a Private Higher Education Institution during the COVID-19 Pandemic [Data set]. Zenodo. https://doi.org/10.5281/zenodo.15479507
# Data: data.csv, translation.csv, dictionary.csv
# License: CC BY 4.0 (stated on the deposit)
# Codebook: data dictionary of the deposit
# 507 students of a private higher education institution in Thailand. Statements are worded in both directions and are as answered.
# Item text: shipped (translation file of the deposit; Thai and English)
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "oonsivilai_2025_learning_burnout")
FILES = {
    'data.csv': ('https://zenodo.org/api/records/15479507/files/Jirasophin_L._rawdata.csv/content',
        '383bfe11ef0a898c4e39a7af6bcbdab006f4506d5a36350f85c4a7011ecec501'),
    'translation.csv': ('https://zenodo.org/api/records/15479507/files/Jirasophin_L._data_translation.csv/content',
        'de1f1557c47a16a922dffe5b82ed37fc5aa551a205f6518ab4e5de0b6087492c'),
    'dictionary.csv': ('https://zenodo.org/api/records/15479507/files/Jirasophin_L._data_dictionary.csv/content',
        '474e9c3a7a5afd2a231aa3a8897546354dd2817f46c8d1a28f361276efb326e1'),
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
    d = pd.read_csv(raw("data.csv"))
    assert len(d) == 507
    d["id"] = range(1, 508)
    d["cov_gender"] = d["Gender"].map({0: "female", 1: "male"})
    d["cov_year"] = d["Year"]
    d["cov_major"] = d["Major"].map({1: "Business Management", 2: "Food Business Management", 3: "Management Sciences", 4: "Liberal Arts", 5: "Communication Arts", 6: "Innovative Agricultural Management",
                                     7: "Creative Education Management", 8: "Engineering and Technology"})
    for name, code, k in (("exhaustion", "EEQ", 19), ("depersonal", "DPQ", 19), ("accomplishment", "PAQ", 18)):
        write("oonsivilai_2025_burnout_" + name, d, [f"{code}{i}" for i in range(1, k + 1)], [1, 2, 3, 4, 5], ["cov_gender", "cov_year", "cov_major"])


if __name__ == "__main__":
    main()
