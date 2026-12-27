#!/usr/bin/env python3
# Source: https://doi.org/10.5061/dryad.8645
# DOI: 10.5061/dryad.8645
# Grace, J. L., & Shaw, K. L. (2011). Coevolution of male mating signal and female preference during early lineage divergence of the Hawaiian cricket, Laupala cerasina. Evolution, 65(8), 2184-2196. https://doi.org/10.1111/j.1558-5646.2011.01278.x
# Data: phonotaxis.xlsx
# License: CC0 1.0 (stated on the deposit)
# Codebook: none
# Female Hawaiian crickets (Laupala cerasina); id is one insect. In each of up to six trials the female walks towards one of two songs that differ in pulse rate.
# resp is 1 when she chose the faster song and 0 when she chose the slower one; no choice is missing. The item code gives the two pulse rates in pulses per second.
# Some of the females caught in 2004 were run through the trials twice; wave numbers the run.
# cov_sample is the year of capture, or lab-reared second generation; cov_population is the place of origin.
# Item text: not shipped -- the items are sounds.
# PII: none; the subjects are insects.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "grace_2011_cricket_song_preference")
FILES = {
    'phonotaxis.xlsx': ('https://datadryad.org/api/v2/files/33651/download',
        'a8815c98fd201337b360bbfa06ef3fac8b4be96c7f1825b26d58c4791ae4b8e7'),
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
    s = pd.read_excel(raw("phonotaxis.xlsx"), sheet_name="Sheet1", header=None).iloc[3:]
    sample, rows = None, []
    for r in s.values.tolist():
        if isinstance(r[0], str) and pd.isna(r[1]):
            sample = r[0]
        elif pd.notna(r[1]) and r[1] != "population":
            first = 5 if sample.startswith("Second") else 4  # that block has an extra family column
            rows.append([sample, str(r[1]).strip(), str(r[2])] + r[first:first + 6])
    items = ["pps_2.0_vs_2.5", "pps_2.2_vs_2.7", "pps_2.4_vs_2.9", "pps_2.6_vs_3.1", "pps_2.8_vs_3.3", "pps_3.0_vs_3.5"]
    d = pd.DataFrame(rows, columns=["sample", "cov_population", "female"] + items)
    assert len(d) == 370
    d["wave"] = d.groupby(["sample", "female"]).cumcount() + 1
    assert d["wave"].max() == 2 and set(d.loc[d["wave"] == 2, "sample"]) == {"2004 Wild-caught females"}
    assert d.groupby(["sample", "female"])["cov_population"].nunique().eq(1).all()
    d["id"] = d.groupby(["sample", "female"], sort=False).ngroup() + 1
    d["cov_sample"] = d["sample"].str.replace(" females", "")
    write("grace_2011_cricket_song_preference", d, items, [0, 1], ["wave", "cov_sample", "cov_population"])


if __name__ == "__main__":
    main()
