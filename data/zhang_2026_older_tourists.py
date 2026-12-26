#!/usr/bin/env python3
# Source: https://doi.org/10.6084/m9.figshare.35049322
# DOI: 10.6084/m9.figshare.35049322
# Zhang, P., Tao, H., Fu, Z., Long, Q., & Li, R. (2026). From Consumption Space toward Living Environment: Scale Development of Older Tourists' Destination Psychological Ownership [Data set]. figshare. https://doi.org/10.6084/m9.figshare.35049322
# Data: dataset.xlsx
# License: CC BY 4.0 (stated on the deposit)
# Codebook: none
# 397 older tourists (50 and over) at a rural long-stay destination in Jiangxi, China. Items 1-5.
# Destination psychological ownership: the 30 items (T1-T30) of the development stage; blocks TR, EC, SI, BE, SR, TE. The final scale has 21 of them.
# LSI is long-stay intention (7 items). Two further blocks, CI (5) and PI (6), are not named in the deposit and are left out.
# Codes of travel mode, marital status and the like are not explained; only gender code, age and self-rated health are kept. Place of origin is left out.
# Item text: not shipped -- item codes only.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "zhang_2026_older_tourists")
FILES = {
    'dataset.xlsx': ('https://ndownloader.figshare.com/files/73014097',
        'b279727db0329314e6161817ff03e8151acc7ddd96ae16a2f28b3812facf8c3d'),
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
    d = pd.read_excel(raw("dataset.xlsx"))
    assert len(d) == 397
    d["id"] = range(1, 398)
    d["cov_gender_code"] = d["Gender"]
    d["cov_age"] = d["Age"]
    d["cov_self_rated_health"] = d["Self-rated health"]
    covs = ["cov_gender_code", "cov_age", "cov_self_rated_health"]
    dpo = {c: c.split("/")[0] for c in d.columns if "/T" in c}
    assert len(dpo) == 30
    write("zhang_2026_destination_ownership", d, dpo, [1, 2, 3, 4, 5], covs)
    write("zhang_2026_long_stay_intention", d, [f"LSI{i}" for i in range(1, 8)], [1, 2, 3, 4, 5], covs)


if __name__ == "__main__":
    main()
