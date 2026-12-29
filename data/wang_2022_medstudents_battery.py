#!/usr/bin/env python3
# Source: https://doi.org/10.6084/m9.figshare.21687494
# DOI: 10.6084/m9.figshare.21687494
# Wang, Z., & Zheng, B. (2022). Dataset Medical students' achievement emotions, self-regulated learning and burnout [Data set]. figshare. https://doi.org/10.6084/m9.figshare.21687494
# Data: Online_learning_perceptions_282ae_.sav
# License: CC BY 4.0 (stated on the deposit)
# Codebook: none
# 282 medical graduate students on online learning. Blocks and names are confirmed by the file's own subscale means.
# Q1_Q24: online self-regulated learning (24, agreement 1-5). Q1_Q13: monitoring and managing strategies (13, untrue to true of me 1-5).
# Q1_Q7_1 to _7: self-efficacy (7). Q1_Q7_1.0 to 4.0: perceived learning progress (4); 5.0 to 7.0: satisfaction (3).
# Q1_Q27: achievement emotions (27). Q1_Q15: burnout (15, never to always 1-5; items 5, 7, 10, 11, 15 are academic efficacy, as answered).
# Item text: not shipped -- no variable labels; value labels give only the answer options.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "wang_2022_medstudents_battery")
FILES = {
    'Online_learning_perceptions_282ae_.sav': ('https://ndownloader.figshare.com/files/38473229',
        '000ac664147a0308b0a6ad978ab087db26489514a8883c084b492789fa417f4b'),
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
    import pyreadstat
    d, _ = pyreadstat.read_sav(raw("Online_learning_perceptions_282ae_.sav"))
    assert len(d) == 282
    d = d.copy()
    d["id"] = range(1, 283)
    d["cov_gender"] = d["Gender"].map({1: "male", 2: "female", 3: "non-binary or third gender", 4: "not stated"})
    for name, cols in {"online_srl": [f"Q1_Q24_{i}" for i in range(1, 25)], "metacognition": [f"Q1_Q13_{i}" for i in range(1, 14)],
                       "self_efficacy": [f"Q1_Q7_{i}" for i in range(1, 8)], "learning_progress": [f"Q1_Q7_{i}.0" for i in range(1, 5)],
                       "satisfaction": [f"Q1_Q7_{i}.0" for i in range(5, 8)], "emotions": [f"Q1_Q27_{i}" for i in range(1, 28)],
                       "burnout": [f"Q1_Q15_{i}" for i in range(1, 16)]}.items():
        write(f"wang_2022_medstudents_{name}", d, cols, [1, 2, 3, 4, 5], ["cov_gender"])


if __name__ == "__main__":
    main()
