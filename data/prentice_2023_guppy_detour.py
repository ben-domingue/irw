#!/usr/bin/env python3
# Source: https://doi.org/10.5061/dryad.66t1g1k71
# DOI: 10.5061/dryad.66t1g1k71
# Prentice, P. M., Thornton, A., Kolm, N., & Wilson, A. J. (2023). Genetic and context-specific effects on individual inhibitory control performance in the guppy (Poecilia reticulata). Journal of Evolutionary Biology, 36(12), 1796-1810. https://doi.org/10.1111/jeb.14241
# Data: IC_full_MS.csv
# License: CC0 1.0 (stated on the deposit)
# Codebook: none
# Guppies (Poecilia reticulata); id is a fish. Nine training trials, finding food at a green disc (training_1 to training_9), then three detour trials, finding food inside a cylinder (detour_1 to detour_3); 1 is success.
# Trials are in the order given. Times are left out: the README says seconds, but the 1440 cap in the detour trials looks like minutes in a day.
# Fish that share an identifier (the same trial appears twice under it) are left out.
# cov_treatment is the cylinder used in the detour trials: 0 clear, 1 marked with lines.
# Item text: not shipped -- trials have no wording.
# PII: none; the subjects are fish.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "prentice_2023_guppy_detour")
FILES = {
    'IC_full_MS.csv': ('https://datadryad.org/api/v2/files/2667665/download',
        '709e462b72e3552463611b8aa20e40d60a779c30e274964b16ac9286c1ff172c'),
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
    d = pd.read_csv(raw("IC_full_MS.csv"))
    assert len(d) == 4291
    d = d[d["ID"].notna()]
    shared = d.loc[d.duplicated(["ID", "rept"]), "ID"].unique()
    d = d[~d["ID"].isin(shared)]
    print(len(shared), "shared identifiers left out")
    d["item"] = d["rept"].map(lambda r: f"training_{r}" if r <= 9 else f"detour_{r - 9}")
    w = d.pivot(index="ID", columns="item", values="success").reset_index()
    w["id"] = range(1, len(w) + 1)
    w["cov_male"] = w["ID"].map(d.groupby("ID")["sexM"].first())
    tested = d[d["treatment"].notna()].groupby("ID")["treatment"]
    w["cov_treatment"] = w["ID"].map(tested.first().where(tested.nunique() == 1)).astype("Int64")
    write("prentice_2023_guppy_detour", w, [f"training_{i}" for i in range(1, 10)] + [f"detour_{i}" for i in range(1, 4)], [0, 1],
          ["cov_male", "cov_treatment"])


if __name__ == "__main__":
    main()
