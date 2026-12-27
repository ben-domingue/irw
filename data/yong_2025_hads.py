#!/usr/bin/env python3
# Source: https://doi.org/10.17605/OSF.IO/73HBA
# DOI: 10.17605/OSF.IO/73HBA
# Yong, M. H., Wo, S. W., & Mei-Hua, L. (2025). Hospital Anxiety and Depression Scale (HADS) in Malaysia and Iran [Data set]. OSF. https://doi.org/10.17605/OSF.IO/73HBA
# Data: data.sav
# License: CC BY-NC 4.0 (stated on the deposit)
# Codebook: labels in the file (covariates only)
# The answers are stored 1 to 4; the item labels do not say what they stand for. Recoded copies and totals are not used.
# Item text: not shipped -- held: the Hospital Anxiety and Depression Scale is a licensed instrument.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "yong_2025_hads")
FILES = {
    'data.sav': ('https://osf.io/download/84dha/',
        '7431dfdc00b456562b12c316817ac2fceb512b01354ba856d332a257d838ff60'),
}

def sav(name):
    """(frame, metadata) of an SPSS file."""
    return pyreadstat.read_sav(raw(name))


def lab(d, m, c):
    """Text of the value labels of column c."""
    return d[c].map({k: v.strip().lower() for k, v in m.variable_value_labels[c].items()})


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
    d, m = sav("data.sav")
    d["id"] = range(1, len(d) + 1)
    d = d[d["Consent"] == 1]
    d["cov_age"] = d["Age"]
    for a, b in (("sex", "Sex"), ("country", "Country"), ("relationship", "RelationshipStatus"), ("education", "Education")):
        d["cov_" + a] = lab(d, m, b)
    d["cov_ses_ladder"] = d["SES_Ladder"]
    covs = ["cov_age", "cov_sex", "cov_country", "cov_relationship", "cov_education", "cov_ses_ladder"]
    write("yong_2025_hads", d, [f"HADS_{s}{i}" for s in "AD" for i in range(1, 8)], [1, 2, 3, 4], covs)


if __name__ == "__main__":
    main()
