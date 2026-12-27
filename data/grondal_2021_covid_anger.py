#!/usr/bin/env python3
# Source: https://doi.org/10.17605/OSF.IO/F8Y3N
# DOI: 10.17605/OSF.IO/F8Y3N (paper 10.1371/journal.pone.0258778)
# Gröndal, M., Ask, K., Luke, T. J., & Winblad, S. (2021). Self-reported impact of the COVID-19 pandemic [Data set]. OSF. https://doi.org/10.17605/OSF.IO/F8Y3N
# Data: data.csv
# License: CC BY 4.0 (stated on the deposit)
# Codebook: CODEBOOK-Covid-19-impact-data.pdf
# In upps 1 is agree strongly and 4 disagree strongly. Year of birth is not carried.
# Item text: not shipped -- the codebook names the scales and subscales but not the wording.
# PII: none; year of birth only, not carried.
# id is the row position in the source file unless stated above; resp is as recorded unless stated above.

import hashlib
import os
import re
import sys
import urllib.request

import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from irw_validate._checks import run_qc  # noqa: E402

OUT = os.path.join(ROOT, "automated_finding", "irw_output")
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "grondal_2021_covid_anger")
FILES = {
    'data.csv': ('https://osf.io/download/b5tmc/',
        '4ea5070b71cbb02ba3627a4f729264b94487dea151f5c6d6209480a157e2c1f9'),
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
    d = pd.read_csv(raw("data.csv"), sep=None, engine="python", encoding="utf-8-sig")
    d["id"] = range(1, len(d) + 1)
    d["cov_gender"] = pd.to_numeric(d["Gender"], errors="coerce").map({1: "female", 2: "male", 3: "other"})
    d["cov_occupation"] = pd.to_numeric(d["Occupation"], errors="coerce").map({1: "employed or studying", 2: "unemployed", 3: "parental or medical leave", 4: "retired", 5: "other"})
    covs = ["cov_gender", "cov_occupation"]
    pick = lambda p: [c for c in d.columns if re.fullmatch(p, c, re.I)]
    for table, p, n, hi in (("upps", r"UPPS_\d+_\d+_\d+", 45, 4), ("staxi_state", r"STAXI_state.*\d", 15, 4), ("staxi_trait", r"STAXI_trait.*\d", 10, 4), ("staxi_reaction", r"STAXI_reac.*\d", 32, 4), ("erq", r"erq_\d+", 10, 7), ("brief_irritability", r"BITe_\d+", 5, 6),
                            ("swls", r"SWLS_\d+", 5, 7), ("covid_impact", r"Covid_19_impact_\d+", 6, 7)):
        items = pick(p)
        assert len(items) == n, (table, items)
        write("grondal_2021_" + table, d, items, list(range(1, hi + 1)), covs)


if __name__ == "__main__":
    main()
