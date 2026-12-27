#!/usr/bin/env python3
# Source: https://doi.org/10.34894/LVXSKZ
# DOI: 10.34894/LVXSKZ
# Tempelaar, D. (2021). Replication Data for: PlosOne 2021 manuscript "Personality traits and academic performance: correcting self-assessed traits with vignettes" [Data set]. DataverseNL. https://doi.org/10.34894/LVXSKZ
# Data: Data.dta
# License: CC0 1.0 (CC0 1.0 on the DataverseNL record)
# Codebook: none
# First-year business and economics students at Maastricht University, 1,257 people. Self-belief, persistence and anxiety (12 items, 1-7) in week 1 (wave 1) and week 5 (wave 2) of a course; Big Five conscientiousness (10) and neuroticism (4), and grit perseverance of effort (6), 1-7, once.
# The three general self-efficacy items are left out: their stored codes do not match the file's value labels. The staircase choice questions are left out because each answer decides the next question.
# Item text: not shipped; the Stata variable labels name published scales and no permission to copy was found.
# PII: the student number is replaced by the row position; previous-school details are left out.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "tempelaar_2021_personality")
FILES = {
    "Data.dta": ("https://dataverse.nl/api/access/datafile/49766?format=original",
        "b66b1f6e27cdc9637f19979476c8f6ccc8f719ec0169c1c0c701b7935682d48b"),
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


def write(table, wide, items, allowed, covs, undo=(), top=None, floor=100):
    """Melt `items` ({source column: item code}) and write one IRW table.

    `undo` lists item codes the deposit had reverse-coded; they are returned to the answer given (top - x).
    """
    items = items if isinstance(items, dict) else {c: c for c in items}
    x = wide[list(items) + covs].rename(columns=items).copy()
    x.insert(0, "id", wide["id"])
    long = x.melt(id_vars=["id"] + covs, value_vars=list(dict.fromkeys(items.values())), var_name="item", value_name="resp")
    long["resp"] = pd.to_numeric(long["resp"], errors="coerce")
    long = long.dropna(subset=["resp"])
    bad = ~long["resp"].isin(allowed)
    if bad.any():
        print(table, "dropped", int(bad.sum()), "cells outside the scale:", sorted(long.loc[bad, "resp"].unique())[:8])
    long = long[~bad]
    long["resp"] = long["resp"].astype(int)
    if undo:
        assert set(undo) <= set(long["item"])
        long["resp"] = long["resp"].where(~long["item"].isin(undo), top - long["resp"])
    key = ["id", "item"] + (["wave"] if "wave" in covs else [])
    long = long[["id", "item", "resp"] + covs].sort_values(key)
    assert not long.duplicated(key).any()
    assert long["id"].nunique() >= floor and long["item"].nunique() == len(set(items.values()))
    fails = [c for c in run_qc(long, permitted_values=allowed) if c.status == "fail"]
    assert not fails, fails
    os.makedirs(OUT, exist_ok=True)
    long.to_csv(os.path.join(OUT, table + ".csv"), index=False)
    print(f"{table}: {long['id'].nunique()} ids, {long['item'].nunique()} items, {len(long)} rows")


def main():
    d = pd.read_stata(raw("Data.dta"), convert_categoricals=False)
    assert len(d) == 1257 and d["ID"].is_unique
    d["id"] = range(1, 1258)
    seven = [1, 2, 3, 4, 5, 6, 7]
    mot = [f"{k}{i}" for k in ("sb", "ps", "an") for i in range(1, 5)]
    x = pd.concat([d[["id"] + [f"{c}_w{w}" for c in mot]].rename(columns={f"{c}_w{w}": c for c in mot}).assign(wave=k) for k, w in ((1, 1), (2, 5))], ignore_index=True)
    write("tempelaar_2021_motivation", x, mot, seven, ["wave"])
    write("tempelaar_2021_big5_c_n", d, [f"big5_C{i}" for i in range(1, 11)] + [f"big5_N{i}" for i in range(1, 5)], seven, [])
    write("tempelaar_2021_grit_effort", d, [f"Griteffort_{i}" for i in range(1, 7)], seven, [])


if __name__ == "__main__":
    main()
