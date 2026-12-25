#!/usr/bin/env python3
# Source: https://zenodo.org/records/18232529
# DOI: 10.5281/zenodo.18232529 (data); replication material for Mayer & Smith (2023), Nature Climate Change
# Mayer, A., & Smith, E. K. (2026). Replication material for "Multidimensional partisanship shapes climate policy support and behaviours" [Data set]. Zenodo.
# Data: MayerSmithPartisanshipCC_DATA.dta
# License: CC BY 4.0 (Zenodo record)
# Codebook: MayerSmithPartisanshipCC_QUESTIONNAIRE.pdf in the deposit
# US adults who lean Republican or Democrat, 1,604 people.
#   trust_institutions     trust_pres, trust_cong, trust_slc, 1 no trust at all to 7 completely trust
#   trust_people           trust_neigh, trust_fam, trust_pplnat, trust_ppl1, 1-7
#   trust_scientists       sci_trust_cc, sci_trust_vax, sci_trust_nuc, sci_trust_evo, 1-7
#   negative_partisanship  neg_part1-5, the other party's members compared with other Americans, 1 a lot less to 5 a lot more
#   expressive_partisanship  eff_part1-8, partisan identity, 1 strongly disagree to 5 strongly agree
# Item text: not shipped in this batch -- wording is in the questionnaire PDF.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "mayer_2023_partisanship")
FILES = {
    "MayerSmithPartisanshipCC_DATA.dta": ("https://zenodo.org/api/records/18232529/files/MayerSmithPartisanshipCC_DATA.dta/content",
        "da47aa228c13dfd091b39e97ddfd68d876d6f63ad802c20592cc50f5a45275de"),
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


def repeated(d, cols):
    """1 for a later row that repeats an earlier row's answers to all of `cols` (3 or more distinct values)."""
    x = d[cols].apply(pd.to_numeric, errors="coerce")
    return (x.duplicated() & (x.nunique(axis=1) >= 3) & (x.notna().sum(axis=1) >= 20)).astype(int)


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
    d, _ = pyreadstat.read_dta(raw("MayerSmithPartisanshipCC_DATA.dta"))
    assert len(d) == 1604, d.shape
    d["id"] = range(1, len(d) + 1)
    d["cov_age_group"] = d["age"].map({1: "18-24", 2: "25-34", 3: "35-44", 4: "45-54", 5: "55-64", 6: "65 or older"})
    d["cov_gender"] = d["female"].map({0: "male", 1: "female"})
    d["cov_party"] = d["party_id2"].map({1: "Republican", 2: "Democrat"})
    covs = ["cov_age_group", "cov_gender", "cov_party"]
    blocks = [("trust_institutions", ["trust_pres", "trust_cong", "trust_slc"], 7),
              ("trust_people", ["trust_neigh", "trust_fam", "trust_pplnat", "trust_ppl1"], 7),
              ("trust_scientists", ["sci_trust_cc", "sci_trust_vax", "sci_trust_nuc", "sci_trust_evo"], 7),
              ("negative_partisanship", [f"neg_part{i}" for i in range(1, 6)], 5),
              ("expressive_partisanship", [f"eff_part{i}" for i in range(1, 9)], 5)]
    d["cov_repeated_row"] = repeated(d, [c for _, cols, _ in blocks for c in cols])
    if d["cov_repeated_row"].any():
        print("repeated rows", int(d["cov_repeated_row"].sum()))
        covs.append("cov_repeated_row")
    for table, cols, top in blocks:
        write("mayer_2023_" + table, d, cols, list(range(1, top + 1)), covs)


if __name__ == "__main__":
    main()
