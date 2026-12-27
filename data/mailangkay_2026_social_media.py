#!/usr/bin/env python3
# Source: https://zenodo.org/records/21963648
# DOI: 10.5281/zenodo.21963648
# Mailangkay, A. (2026). Predicting Social Media Acceptance Using UTAUT Constructs and Machine Learning Classification [Data set]. Zenodo. https://doi.org/10.5281/zenodo.21963648
# Data: Dataset_SocialMediaAcceptance_563.xlsx
# License: CC BY 4.0 (stated on the deposit)
# Codebook: none
# Answers run 1 to 6. The scale means and the acceptance label are not used.
# Item codes and construct names follow the code prefixes of the file and the title of the study.
# 1 later row that repeats the whole of an earlier row is dropped.
# Item text: not shipped -- the scales are published ones or adapted from them, with no grant found; the file has item codes only.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "mailangkay_2026_social_media")
FILES = {
    'Dataset_SocialMediaAcceptance_563.xlsx': ('https://zenodo.org/api/records/21963648/files/Dataset_SocialMediaAcceptance_563.xlsx/content',
        'bc1622f4304948f91d48cecc2e25571e1594ba109a8cfcadff8e3a45a6a5c881'),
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
    d = pd.read_excel(raw('Dataset_SocialMediaAcceptance_563.xlsx'))
    assert len(d) == 563
    items = sorted(set([f"PE{i}" for i in range(1, 6)]) | set([f"EE{i}" for i in range(1, 6)]) | set([f"SI{i}" for i in range(1, 6)]) | set([f"FC{i}" for i in range(1, 6)]) | set([f"BI{i}" for i in range(1, 6)]))
    d = d[~(d.duplicated() & (d[items].nunique(axis=1) >= 3))].reset_index(drop=True)
    assert len(d) == 562
    d["id"] = range(1, 563)
    d["cov_gender"] = d["Gender"].map({"Pria": "male", "Wanita": "female"})
    d["cov_age_band"] = d["Age"]
    d["cov_usage_time"] = d["UsageTime"]
    covs = ['cov_gender', 'cov_age_band', 'cov_usage_time']
    write("mailangkay_2026_social_media_pe", d, [f"PE{i}" for i in range(1, 6)], list(range(1, 7)), covs)
    write("mailangkay_2026_social_media_ee", d, [f"EE{i}" for i in range(1, 6)], list(range(1, 7)), covs)
    write("mailangkay_2026_social_media_si", d, [f"SI{i}" for i in range(1, 6)], list(range(1, 7)), covs)
    write("mailangkay_2026_social_media_fc", d, [f"FC{i}" for i in range(1, 6)], list(range(1, 7)), covs)
    write("mailangkay_2026_social_media_bi", d, [f"BI{i}" for i in range(1, 6)], list(range(1, 7)), covs)


if __name__ == "__main__":
    main()
