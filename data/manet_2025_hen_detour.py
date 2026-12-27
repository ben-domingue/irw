#!/usr/bin/env python3
# Source: https://doi.org/10.5281/zenodo.14920238
# DOI: 10.5281/zenodo.14920238
# Manet, M., Kliphuis, S., Rodenburg, T. B., Goerlich, V., Tuyttens, F., & Nordquist, R. (2025). Shining Light On The Laying Hen Brain: The Effect Of Light During Incubation Depends On Cognitive Task And Hybrid. Animal Behavior and Cognition, 12(1), 45-68. https://doi.org/10.26451/abc.09.01.03.2022
# Data: detour_test.xlsx
# License: CC BY 4.0 (stated on the deposit)
# Codebook: https://zenodo.org/api/records/14920238/files/Dataset_DetourTest_Manet_2025.xlsx/content
# Laying hen chicks; id is one chick, 198 chicks. In each of six trials the chick walks around a barrier and passes it on the left or on the right.
# resp is 1 for the right side and 0 for the left; X (no choice) is missing. The item code is the trial column, B1 to B6.
# cov_genetics is the hybrid (brown ISA Brown, white Dekalb White); cov_incubation is light or dark incubation.
# Item text: not shipped -- there is no wording.
# The names and initials of the staff who ran the tests are in the source file and are not used.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "manet_2025_hen_detour")
FILES = {
    'detour_test.xlsx': ('https://zenodo.org/api/records/14920238/files/Dataset_DetourTest_Manet_2025.xlsx/content',
        'f6d5e37f7b5498c8578ac28005e06c48bbb305b2e6bba556e198ce5d68baac51'),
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
    d = pd.read_excel(raw("detour_test.xlsx"), sheet_name="OverviewR2Lat")
    assert len(d) == 198 and d["Chick"].is_unique
    trials = [f"B{i}" for i in range(1, 7)]
    assert set(d[trials].values.ravel()) == {"L", "R", "X"}
    d[trials] = d[trials].apply(lambda c: c.map({"L": 0, "R": 1}))
    d["id"] = range(1, 199)
    d["cov_genetics"], d["cov_incubation"] = d["Genetics"], d["Incubation"]
    write("manet_2025_hen_detour", d, trials, [0, 1], ["cov_genetics", "cov_incubation"])


if __name__ == "__main__":
    main()
