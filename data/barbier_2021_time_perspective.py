#!/usr/bin/env python3
# Source: https://zenodo.org/records/5155176
# DOI: 10.5281/zenodo.5155176
# Paper: Barbier, Chesterman & Lo Monaco (2021), French Validation of the Boyd and Zimbardo (1997) Transcendental-Future Time Perspective Scale, Zenodo.
# Data: TFTP.xls
# License: CC BY 4.0
# Codebook: none
# 256 French adults. Transcendental-Future Time Perspective scale (10 items, 1-5), Consideration
# of Future Consequences (14 items, 1-7) and a 15-item Zimbardo Time Perspective Inventory (1-5).
# The file holds the answer words; the numbers are assigned here from "not at all" up, and no item
# is reversed.
# The Schwartz value ranking is not built. Religion and nationality are not carried.
# Item text: not shipped -- the French statements are the column headers; rights to the wording were not checked.
# PII: platform response id and submission times are dropped.
# id is the row position in the source file; resp is as recorded unless stated above.

import hashlib
import os
import sys
import urllib.request

import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from irw_validate._checks import run_qc  # noqa: E402

OUT = os.path.join(ROOT, "automated_finding", "irw_output")
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "barbier_2021_time_perspective")
FILES = {
    "TFTP.xls": ("https://zenodo.org/api/records/5155176/files/Barbier,%20M.,%20Chesterman,%20A.,%20&%20Lo%20Monaco,%20G.%20(2021).%20French%20Validation%20of%20the%20Boyd%20and%20Zimbardo%20(1997)%20Transcendental-Future%20Time%20Perspective%20Scale..xls/content",
        "1cf8764cf468d51f763cfc9252e7dce7b22d7b54682626d2de203ef7c2574a86"),
}


def raw(name):
    """Download once, check the sha256, return the local path."""
    url, sha = FILES[name]
    os.makedirs(CACHE, exist_ok=True)
    path = os.path.join(CACHE, name)
    if not os.path.exists(path):
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (research data)"})
        with urllib.request.urlopen(req, timeout=300) as r, open(path, "wb") as fh:
            fh.write(r.read())
    with open(path, "rb") as fh:
        assert hashlib.sha256(fh.read()).hexdigest() == sha, name + " changed at the source"
    return path


def write(table, wide, items, allowed, covs):
    """Melt `items` ({source column: item code}) and write one IRW table."""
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
    long = long[["id", "item", "resp"] + covs].sort_values(["id", "item"])
    assert not long.duplicated(["id", "item"] + (["wave"] if "wave" in covs else [])).any()
    assert long["id"].nunique() >= 100 and long["item"].nunique() == len(items)
    fails = [c for c in run_qc(long, permitted_values=allowed) if c.status == "fail"]
    assert not fails, fails
    os.makedirs(OUT, exist_ok=True)
    long.to_csv(os.path.join(OUT, table + ".csv"), index=False)
    print(f"{table}: {long['id'].nunique()} ids, {long['item'].nunique()} items, {len(long)} rows")


def main():
    d = pd.read_excel(raw("TFTP.xls"))
    assert d.shape == (256, 63), d.shape
    cols = list(d.columns)
    d["id"] = range(1, len(d) + 1)
    d["cov_age"] = d[[c for c in cols if "votre âge" in c][0]]
    d["cov_gender"] = d[[c for c in cols if c.startswith("Vous êtes")][0]].map({"Une femme": "female", "Un homme": "male"})
    like5 = ["Pas du tout caractéristique", "Pas caractéristique", "Neutre", "Caractéristique", "Tout à fait caractéristique"]
    like7 = ["Ne me correspond pas du tout", "Ne me correspond pas", "Ne me correspond plutôt pas", "Neutre",
             "Me correspond plutôt", "Me correspond", "Me correspond tout à fait"]
    # headers are "<instruction> [<statement>]"; item codes number the statements in file order
    for table, p, a, b, words in [("tftp", "TFTP", 5, 15, like5), ("cfc14", "CFC", 15, 29, like7), ("ztpi15", "ZTPI", 29, 44, like5)]:
        key = {w: k for k, w in enumerate(words, 1)}
        block = cols[a:b]
        assert all(c.rstrip().endswith("]") for c in block) and set(d[block].stack().dropna()) == set(words)
        d[block] = d[block].apply(lambda s: s.map(key))
        write("barbier_2021_" + table, d, {c: f"{p}{i}" for i, c in enumerate(block, 1)}, list(key.values()), ["cov_age", "cov_gender"])


if __name__ == "__main__":
    main()
