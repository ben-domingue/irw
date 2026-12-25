#!/usr/bin/env python3
# Source: https://zenodo.org/records/21461015
# DOI: 10.1080/09644016.2026.2718610
# Paper: Gomm & Quoß (2026), Environmental Politics.
# Data: envatt_reduced.Rda
# License: CC BY 4.0
# Codebook: none
# Swiss general population panel, 8,250 people, German, French or Italian. Environmental concern
# items of Diekmann and Preisendörfer (12), ISSP environment items (9), New Ecological Paradigm
# (15), climate attitudes (6) and ecological behaviour (9), all 1-5.
# Direction: sceptical statements are already reverse-scored in the file, so 5 is always the more
# environmentally concerned end. The replication script summarises each item (for example NEP 10,
# "Ecological crisis exaggerated"), and every item correlates positively with the rest of its
# scale.
# Item text: not shipped -- the replication script has short English summaries of the items, not their wording.
# PII: no names, contact details, dates or locations in the file.
# id is the row position in the source file; resp is as recorded unless stated above.

import hashlib
import os
import sys
import urllib.request

import pandas as pd
import pyreadr

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from irw_validate._checks import run_qc  # noqa: E402

OUT = os.path.join(ROOT, "automated_finding", "irw_output")
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "gomm_2026_environmental_concern")
FILES = {
    "envatt_reduced.Rda": ("https://zenodo.org/api/records/21461015/files/envatt_reduced.Rda/content",
        "c4837d4008ee621426cb78bf06ed7664029fe5f54f7f0f3cd89c90be374362e4"),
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
    d = pyreadr.read_r(raw("envatt_reduced.Rda"))["w7"]
    assert d.shape == (8250, 72), d.shape
    d["id"] = range(1, len(d) + 1)
    d["cov_gender"] = d["gender"].str.lower()
    d["cov_age_group"] = d["agegroup"].astype(str).where(d["agegroup"].notna())
    d["cov_language"] = d["language"].astype(str).where(d["language"].notna())
    for table, p, n in [("diekmann_preisendoerfer", "w7_q10x", 12), ("issp_environment", "issp", 9), ("nep", "nep", 15),
                        ("climate_attitude", "climate", 6), ("environmental_behaviour", "kaiser", 9)]:
        write("gomm_2026_" + table, d, {f"{p}{i}": f"{p}{i}" for i in range(1, n + 1)}, [1, 2, 3, 4, 5], ["cov_gender", "cov_age_group", "cov_language"])


if __name__ == "__main__":
    main()
