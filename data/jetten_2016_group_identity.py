#!/usr/bin/env python3
# Source: https://doi.org/10.5061/dryad.3h46r
# DOI: 10.5061/dryad.3h46r
# Jetten, J., Branscombe, N. R., Haslam, S. A., Haslam, C., Cruwys, T., Jones, J. M., Cui, L., Dingle, G., Liu, J., Murphy, S., Thai, A., Walter, Z., & Zhang, A. (2016). Data from: Having a lot of a good thing: multiple important group memberships as a source of self-esteem [Data set]. Dryad. https://doi.org/10.5061/dryad.3h46r
# Data: study4.sav
# License: CC0 1.0 (stated on the deposit)
# Codebook: variable labels of the data file
# 302 students of the University of Kansas (study 4 of the paper). The other files of the deposit hold too few people, few items, repeated rows or dates of birth and are not used. The answers are as given; reversed copies (names ending in r) are not used. One answer of 8 to cse16 is outside the scale and dropped.
# Item text: shipped for the Rosenberg scale (variable labels; public domain); not shipped for the other published scales (Collective Self-Esteem Scale, Sport Spectator Identification Scale, patriotism scale); the variable labels have the wording
# PII: none in the file.
# id is the row position in the source file unless stated above; resp is as recorded unless stated above.

import hashlib
import os
import sys
import urllib.request

import pandas as pd
import pyreadstat

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from irw_validate._checks import run_qc  # noqa: E402

OUT = os.path.join(ROOT, "automated_finding", "irw_output")
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "jetten_2016_group_identity")
FILES = {
    'study4.sav': ('https://datadryad.org/api/v2/files/22205/download',
        '1171dc3c77617d1016c7a69a3e3c9366e08ec6631121d47100465824d1e27505'),
}

def sav(path):
    x, m = pyreadstat.read_sav(path)
    return x, m.variable_value_labels


def raw(name):
    """Download once (Dryad needs an API token in DRYAD_TOKEN), check the sha256, return the local path."""
    url, sha = FILES[name]
    os.makedirs(CACHE, exist_ok=True)
    path = os.path.join(CACHE, name)
    if not os.path.exists(path):
        req = urllib.request.Request(url, headers={"User-Agent": "irw-pipeline/1.0"})
        # Not sent on to the storage host Dryad redirects to, which refuses it with a 400.
        req.add_unredirected_header("Authorization", "Bearer " + os.environ["DRYAD_TOKEN"])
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
    d, lab = sav(raw("study4.sav"))
    assert len(d) == 302
    d["id"] = range(1, 303)
    d["cov_age"] = d["Age"].astype("Int64")
    q = lambda p, n: [f"{p}{i}" for i in range(1, n + 1)]
    write("jetten_2016_self_esteem", d, q("self", 10), [1, 2, 3, 4, 5, 6, 7], ["cov_age"])
    write("jetten_2016_collective_self_esteem", d, q("cse", 16), [1, 2, 3, 4, 5, 6, 7], ["cov_age"])
    write("jetten_2016_gender_identity", d, q("g", 20), [1, 2, 3, 4, 5, 6, 7, 8], ["cov_age"])
    write("jetten_2016_team_identity", d, q("ku", 7), [1, 2, 3, 4, 5, 6, 7, 8], ["cov_age"])
    write("jetten_2016_patriotism", d, q("pt", 11), [1, 2, 3, 4, 5, 6, 7], ["cov_age"])


if __name__ == "__main__":
    main()
