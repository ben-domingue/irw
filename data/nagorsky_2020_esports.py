#!/usr/bin/env python3
# Source: https://journals.plos.org/plosone/article?id=10.1371/journal.pone.0237584
# DOI: 10.1371/journal.pone.0237584
# Paper: Nagorsky & Wiemeyer (2020), PLOS ONE 15(8), e0237584; correction 16(4), e0250316.
# Data: S1_Data.sav
# License: CC BY 4.0 (stated on the article page; the data file is the article's own supporting information)
# Codebook: none; English variable and value labels in the .sav file
# 1,835 players of five esports titles. Reasons for playing (5 items, 1 does not apply at all to 5
# fully applies), importance of 19 competences and of 8 training areas (1 not important at all to
# 5 very important), and how often the 8 areas are trained (1 never to 5 very often).
# MOTIV_06 ("other") is left out: only those who wrote something answered it.
# Item text: not shipped -- English item labels are in the .sav; they are short topic names, not the questions as asked.
# PII: two free-text "other" columns are not carried; no identifiers.
# id is the row position in the source file; resp is as recorded unless stated above.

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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "nagorsky_2020_esports")
FILES = {
    "S1_Data.sav": ("https://journals.plos.org/plosone/article/file?type=supplementary&id=10.1371/journal.pone.0237584.s001",
        "b024e6f09146df1e6921646f33dac16342af78b1f515a383227e2a344257f143"),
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
    assert not long.duplicated(["id", "item"]).any()
    assert long["id"].nunique() >= 100 and long["item"].nunique() == len(items)
    fails = [c for c in run_qc(long, permitted_values=allowed) if c.status == "fail"]
    assert not fails, fails
    os.makedirs(OUT, exist_ok=True)
    long.to_csv(os.path.join(OUT, table + ".csv"), index=False)
    print(f"{table}: {long['id'].nunique()} ids, {long['item'].nunique()} items, {len(long)} rows")


def main():
    d, m = pyreadstat.read_sav(raw("S1_Data.sav"))
    assert d.shape == (1835, 75), d.shape
    d["id"] = range(1, len(d) + 1)
    d["cov_age"] = d["ALTER"]
    for src, cov in [("GESCHLECHT", "cov_gender"), ("SPIEL", "cov_game"), ("FÄHIGKEIT", "cov_skill_level")]:
        d[cov] = d[src].map(m.variable_value_labels[src])
    covs = ["cov_age", "cov_gender", "cov_game", "cov_skill_level"]
    for name, p, n in [("motivation", "MOTIV", 5), ("competence_importance", "KOMPETENZ", 19),
                       ("training_importance", "TW", 8), ("training_frequency", "TH", 8)]:
        write("nagorsky_2020_" + name, d, {f"{p}_{i:02d}": f"{p}_{i:02d}" for i in range(1, n + 1)}, [1, 2, 3, 4, 5], covs)


if __name__ == "__main__":
    main()
