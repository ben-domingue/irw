#!/usr/bin/env python3
# Source: https://doi.org/10.21950/Z9ZCOO
# DOI: 10.21950/Z9ZCOO
# Bernabé, M. (2026). Perfectionism and academic engagement, the mediating role of passion for the studies [Data set]. e-cienciaDatos. https://doi.org/10.21950/Z9ZCOO
# Data: data.csv
# License: CC0 1.0 (CC0 1.0 on the e-cienciaDatos record)
# Codebook: readme-es.txt
# University students in Spain, 545 people. Academic engagement (UWES-S type, 17, 1-7), passion for studying (14, 1-5) and perfectionism (14, 1-5).
# Item text: not shipped; the readme lists the variables without wording.
# PII: year of birth, centre and degree codes are left out.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "bernabe_2026_perfectionism")
FILES = {
    "data.csv": ("https://edatos.consorciomadrono.es/api/access/datafile/49932?format=original",
        "131ac663810c205fb365d28ce838ac58fb18edacce58dc2bc3d96530a7134035"),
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
    d = pd.read_csv(raw("data.csv"), sep=None, engine="python", encoding="utf-8-sig")
    assert len(d) == 545
    d["id"] = range(1, 546)
    d["cov_gender"], d["cov_course_year"] = d["GENERO"], d["CURSO"]
    covs = ["cov_gender", "cov_course_year"]
    write("bernabe_2026_engagement", d, [f"ENG_{i}" for i in range(1, 18)], [1, 2, 3, 4, 5, 6, 7], covs)
    write("bernabe_2026_passion", d, [f"PA_{i}" for i in range(1, 15)], [1, 2, 3, 4, 5], covs)
    write("bernabe_2026_perfectionism", d, [f"PER_{i}" for i in range(1, 15)], [1, 2, 3, 4, 5], covs)


if __name__ == "__main__":
    main()
