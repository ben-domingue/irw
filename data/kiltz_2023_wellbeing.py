#!/usr/bin/env python3
# Source: https://doi.org/10.34894/WLTWCQ
# DOI: 10.34894/WLTWCQ
# Kiltz, L., Trippenzee, M., Fleer, J., Fokkens-Bruinsma, M., & Jansen, E. P. W. A. (2023). Student Well-being in Times of COVID-19 in the Netherlands [Data set]. DataverseNL. https://doi.org/10.34894/WLTWCQ
# Data: Data_Kiltz.sav
# License: CC0 1.0 (CC0 1.0 on the DataverseNL record)
# Codebook: Supplementary_Information_III codebook; Supplementary_Information_I questionnaire
# University students in the Netherlands during the COVID-19 pandemic, 918 rows, 2021. WHO-5 (1-6), PANAS (20, 1-5), Self-Compassion Scale short form (12, 1-5), Self-Regulation Scale (10, 1-4), Brief Resilience Scale (6, 1-5), Posttraumatic Growth Inventory short form (10, 1-6), Intolerance of Uncertainty Scale (12, 1-5) and Basic Psychological Need Satisfaction and Frustration Scale (24, 1-5).
# People who declined consent are left out.
# Item text: not shipped; all eight are published scales with their own terms. The questionnaire is in the deposit as a PDF.
# PII: free text about living space and equipment is left out.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "kiltz_2023_wellbeing")
FILES = {
    "Data_Kiltz.sav": ("https://dataverse.nl/api/access/datafile/353962?format=original",
        "333ed1b1388e52b40043ff237795b2e2b37103a621ce61fa0130c777da3e8783"),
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
    d = pd.read_spss(raw("Data_Kiltz.sav"), convert_categoricals=False)
    assert len(d) == 918
    d["id"] = range(1, 919)
    d = d[d["consent"] != 2].copy()
    d["cov_relationship"], d["cov_studies"], d["cov_year_of_studies"] = d["relationship"], d["studies"], d["yearofstudies"]
    covs = ["cov_relationship", "cov_studies", "cov_year_of_studies"]
    for col, n, top, name in (("WHO5", 5, 6, "who5"), ("PANAS", 20, 5, "panas"), ("SCS", 12, 5, "scs_sf"), ("SRS", 10, 4, "self_regulation"),
                              ("BRS", 6, 5, "brs"), ("PGI", 10, 6, "pgi_sf"), ("IUS", 12, 5, "ius12"), ("BPNSNF", 24, 5, "bpnsnf")):
        write(f"kiltz_2023_{name}", d, [f"{col}_{i}" for i in range(1, n + 1)], list(range(1, top + 1)), covs)


if __name__ == "__main__":
    main()
