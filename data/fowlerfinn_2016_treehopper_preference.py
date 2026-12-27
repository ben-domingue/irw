#!/usr/bin/env python3
# Source: https://doi.org/10.5061/dryad.j11m6
# DOI: 10.5061/dryad.j11m6
# Fowler‐Finn, K. D., Cruz, D. C., & Rodríguez, R. L. (2016). Local population density and group composition influence the signal‐preference relationship in Enchenopa treehoppers (Hemiptera: Membracidae). Journal of Evolutionary Biology, 30(1), 13-25. https://doi.org/10.1111/jeb.12994
# Data: EbinotataFemalesRaw.xlsx
# License: CC0 1.0 (stated on the deposit)
# Codebook: none
# Female treehoppers (Enchenopa binotata); id is one insect, 125 insects. Each heard 19 recorded male signals that differ in frequency (145 to 225 Hz).
# resp is the number of times the female answered the signal, 0 to 4. The item code gives the frequency.
# cov_density is the number of insects per plant in the rearing treatment (10, 20 or 50).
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "fowlerfinn_2016_treehopper_preference")
FILES = {
    'EbinotataFemalesRaw.xlsx': ('https://datadryad.org/api/v2/files/20848/download',
        '442a13dd31f0c486a6c300b8e0d210ce6e603586242be1e871383abdbeed6d10'),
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
    d = pd.read_excel(raw("EbinotataFemalesRaw.xlsx"))
    assert len(d) == 2375 and not d.duplicated(["Female ID", "Stimulus frequency"]).any()
    d["code"] = "freq_" + d["Stimulus frequency"].astype(str)
    w = d.pivot(index="Female ID", columns="code", values="# responses").reset_index()
    w["cov_density"] = w["Female ID"].map(d.groupby("Female ID")["Treatment"].first())
    w["id"] = range(1, len(w) + 1)
    write("fowlerfinn_2016_treehopper_preference", w, sorted(d["code"].unique()), [0, 1, 2, 3, 4], ["cov_density"])


if __name__ == "__main__":
    main()
