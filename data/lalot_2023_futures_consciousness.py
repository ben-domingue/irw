#!/usr/bin/env python3
# Source: https://osf.io/zxwnp/
# DOI: 10.17605/OSF.IO/ZXWNP
# Lalot, F. (2023). Green Dreams Are Made of This: Futures Consciousness and Proenvironmental Engagement [Data set]. OSF.
# Data: data FC-PEB Study1.xlsx, data FC-PEB Study2.xlsx
# License: CC BY 4.0 (OSF node)
# Codebook: none; the deposited R scripts name the scales
# Adults, Study 1 N=242 and Study 2 N=800.
#   futures_consciousness  Futures Consciousness Scale, 20 items, 1-5, both studies (cov_study)
#   time_perspective       ZTPI_1-13, future time perspective items, 1-5, Study 1
#   environmental_behavior PEB_1-13, 1-5, Study 1
#   value_orientations     EGO1-4, ALT1-4, BIO1-4, egoistic, altruistic and biospheric values, 1-9, Study 2
#   environmental_action   STEWARD1-3, SOCIAL1-4, CITIZ1-4, 1-5, Study 2
# Study 1 numbers the futures items FC1-20 and Study 2 names them by subscale. FC1-4 is TIME1-4, FC5-8 AGENCY, FC9-12 OPEN,
#   FC13-16 SYSTEM and FC17-20 CONCERN: the Study 1 script averages the same blocks, and FC12 and OPEN4 are the one item both
#   scripts reverse. The Study 2 names are used. Answers are as given, before that reversal.
# Left out: CFC_1-14 (codes 1-5 mixed with 7, 8 and 9, not explained), and the Study 2 carbon footprint questions.
# Item text: not shipped -- no item wording in the deposit; the scale is published.
# PII: none in the files; region is not carried over.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "lalot_2023_futures_consciousness")
FILES = {
    "data_FC-PEB_Study1.xlsx": ("https://osf.io/download/eg4nr/",
        "154469b37fd32acb8486fe79a6ba9d8a5469bc88fa3f636ae7c2d6299bcde70f"),
    "data_FC-PEB_Study2.xlsx": ("https://osf.io/download/dzxpf/",
        "bda378991180011f59fc2d4f6c06a0822cc0c7ffa5befc7cf39f76cb6e436796"),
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
    a = pd.read_excel(raw("data_FC-PEB_Study1.xlsx"))
    b = pd.read_excel(raw("data_FC-PEB_Study2.xlsx"))
    assert len(a) == 242 and len(b) == 800
    fc = [f"{p}{i}" for p in ("TIME", "AGENCY", "OPEN", "SYSTEM", "CONCERN") for i in range(1, 5)]
    a = a.rename(columns={f"FC{i}": c for i, c in enumerate(fc, start=1)})
    a["id"], b["id"] = range(1, 243), range(243, 1043)
    a["cov_age"], b["cov_age"] = a["age"], b["AGE"]
    a["cov_study"], b["cov_study"] = "Study 1", "Study 2"
    for d in (a, b):
        d["cov_age"] = pd.to_numeric(d["cov_age"], errors="coerce").round().astype("Int64")
    ztpi, peb = [f"ZTPI_{i}" for i in range(1, 14)], [f"PEB_{i}" for i in range(1, 14)]
    val = [f"{p}{i}" for p in ("EGO", "ALT", "BIO") for i in range(1, 5)]
    act = [f"{p}{i}" for p, k in (("STEWARD", 3), ("SOCIAL", 4), ("CITIZ", 4)) for i in range(1, k + 1)]
    assert not repeated(a, fc + ztpi + peb).any() and not repeated(b, fc + val + act).any()
    r5 = [1, 2, 3, 4, 5]
    both = pd.concat([a[["id", "cov_age", "cov_study"] + fc], b[["id", "cov_age", "cov_study"] + fc]], ignore_index=True)
    write("lalot_2023_futures_consciousness", both, fc, r5, ["cov_age", "cov_study"])
    write("lalot_2023_time_perspective", a, ztpi, r5, ["cov_age"])
    write("lalot_2023_environmental_behavior", a, peb, r5, ["cov_age"])
    write("lalot_2023_value_orientations", b, val, list(range(1, 10)), ["cov_age"])
    write("lalot_2023_environmental_action", b, act, r5, ["cov_age"])


if __name__ == "__main__":
    main()
