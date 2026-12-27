#!/usr/bin/env python3
# Source: https://doi.org/10.6084/m9.figshare.35044306
# DOI: 10.6084/m9.figshare.35044306
# Asante, G., & Zhang, C. (2026). A multigroup test of the Theory of Planned Behavior in Ghana's emerging NEV market [Data set]. figshare. https://doi.org/10.6084/m9.figshare.35044306
# Data: NEV_Ghana_Study_Data.csv
# License: CC BY 4.0 (stated in the deposit's DataCite record)
# Codebook: none
# Answers run 1 to 5. The blocks PQ, TEC, ENV and SOC are not built: the deposit does not say what they stand for; behavioral control has two items only.
# Item codes and construct names follow the code prefixes of the file and the title of the study.
# 5 later rows that repeat the whole of an earlier row are dropped.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "asante_2026_nev")
FILES = {
    'NEV_Ghana_Study_Data.csv': ('https://ndownloader.figshare.com/files/71580211',
        '13267e57abeed3e39e2886aef4a00f4c43ca2280a7a2b58806a72553ad676acb'),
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
    d = pd.read_csv(raw('NEV_Ghana_Study_Data.csv'))
    assert len(d) == 528
    items = sorted(set([f"PV{i}" for i in range(1, 4)]) | set([f"SN{i}" for i in range(1, 4)]) | set([f"ATT{i}" for i in range(1, 5)]) | set(["BI1", "BI2", "BI4"]))
    d = d[~(d.duplicated() & (d[items].nunique(axis=1) >= 3))].reset_index(drop=True)
    assert len(d) == 523
    d["id"] = range(1, 524)
    d["cov_familiarity"] = d["familiarity_group"]
    d["cov_age_band"] = d["age"]
    d["cov_gender"] = d["gender"]
    d["cov_education"] = d["education"]
    d["cov_vehicle"] = d["vehicle_own"]
    covs = ['cov_familiarity', 'cov_age_band', 'cov_gender', 'cov_education', 'cov_vehicle']
    write("asante_2026_nev_perceived_value", d, [f"PV{i}" for i in range(1, 4)], list(range(1, 6)), covs)
    write("asante_2026_nev_norm", d, [f"SN{i}" for i in range(1, 4)], list(range(1, 6)), covs)
    write("asante_2026_nev_attitude", d, [f"ATT{i}" for i in range(1, 5)], list(range(1, 6)), covs)
    write("asante_2026_nev_intention", d, ["BI1", "BI2", "BI4"], list(range(1, 6)), covs)


if __name__ == "__main__":
    main()
