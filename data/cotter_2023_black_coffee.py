#!/usr/bin/env python3
# Source: https://zenodo.org/records/7542610
# DOI: 10.5281/zenodo.7542610
# Ristenpart, W., Cotter, A. R., & Guinard, J.-X. (2023). Consumer preference data for black coffee [Data set]. Zenodo. https://doi.org/10.5281/zenodo.7542610
# Data: data.csv
# License: CC0 1.0 (stated on the deposit)
# Codebook: README.txt
# 118 people each tasted 27 black coffees. The coffee is the item: water temperature, total dissolved solids and percent extraction, as in 87-1.0-16. For ratings on several attributes the item is attribute and coffee. The four just-about-right ratings run from 1 too little (much too cold, much too thin) over 3 just about right to 5 too much.
# Item text: shipped (README.txt describes brews, attributes and scales)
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "cotter_2023_black_coffee")
FILES = {
    'data.csv': ('https://zenodo.org/api/records/7542610/files/cotter_dataset.csv/content',
        '931aff6185381d5079bf93c4727bbbe65ff58ecfb524d2d3b6046eead2009114'),
}


def raw(name):
    """Download once, check the sha256, return the local path."""
    url, sha = FILES[name]
    os.makedirs(CACHE, exist_ok=True)
    path = os.path.join(CACHE, name)
    if not os.path.exists(path):
        req = urllib.request.Request(url, headers={"User-Agent": "irw-pipeline/1.0"})
        with urllib.request.urlopen(req, timeout=1200) as r:
            body = r.read()
        assert hashlib.sha256(body).hexdigest() == sha, name + " changed at the source"
        with open(path, "wb") as fh:
            fh.write(body)
    with open(path, "rb") as fh:
        assert hashlib.sha256(fh.read()).hexdigest() == sha, name + " changed at the source"
    return path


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
    d = pd.read_csv(raw("data.csv"))
    assert len(d) == 3186 and not d.duplicated(["Judge", "Brew"]).any()
    d["Brew"] = d["Brew"].str.strip()
    def wide(cols, prefix=True):
        x = d.melt(id_vars=["Judge", "Brew"], value_vars=cols, var_name="a", value_name="v")
        x["item"] = x["a"] + "_" + x["Brew"] if prefix else x["Brew"]
        return x.pivot(index="Judge", columns="item", values="v").reset_index().rename(columns={"Judge": "id"})
    notes = ["Tea.floral", "Fruit", "Citrus", "Green.veg", "Paper.wood", "Burnt", "Cereal", "Nutty", "Dark.chocolate", "Caramel", "Bitter", "Astringent", "Roasted", "Sour", "Thick.viscous", "Sweet", "Rubber"]
    for name, cols, ok in (("liking", ["Liking"], list(range(1, 10))), ("purchase_intent", ["Purchase.intent"], [1, 2, 3, 4, 5]), ("just_about_right", ["Temp", "Flavor.intensity", "Acidity", "Mouthfeel"], [1, 2, 3, 4, 5]), ("flavor_notes", notes, [0, 1])):
        w = wide(cols, len(cols) > 1)
        write("cotter_2023_coffee_" + name, w, [c for c in w.columns if c != "id"], ok, [])


if __name__ == "__main__":
    main()
