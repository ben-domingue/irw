#!/usr/bin/env python3
# Source: https://doi.org/10.5683/SP2/JSSZW9
# DOI: 10.5683/SP2/JSSZW9
# de la Sablonnière, R., Nugier, A., Kadhim, N., Kleinlogel, E. P., Pelletier-Dumas, M., & Guimond, S. (2019). The Impact of National Integration Policies on Prejudice and Psychological Well-being: The Fundamental Role of the Clarity and Coherence of Integration Policies [European Journal of Social Psychology] [Data set]. Borealis. https://doi.org/10.5683/SP2/JSSZW9
# Data: QC_FR_EJSP_22_11_19.sav
# License: CC0 1.0 (CC0 1.0 on the Borealis record)
# Codebook: none
# Adults in France and Quebec, 1,852 people. Endorsement of five integration policies and perceived norms about them (4 statements each), clarity and consistency of the policy, feelings toward groups, prejudice, and life satisfaction.
# Item codes are the column names (block and position). block15_3r and block15_6r are reversed copies of answers already in the file and are left out.
# Item text: not shipped; the variable labels give the topic of each block and the position only, no wording.
# PII: the panel's case number is replaced by the row position.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "delasablonniere_2019_integration")
FILES = {
    "QC_FR_EJSP_22_11_19.sav": ("https://borealisdata.ca/api/access/datafile/85104?format=original",
        "a920a77064ad0c1a170321235d94c9a252479504c5a358203895ba8c7cb9f700"),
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
    d = pd.read_spss(raw("QC_FR_EJSP_22_11_19.sav"), convert_categoricals=False)
    assert len(d) == 1852
    d["id"] = range(1, 1853)
    d["cov_age"], d["cov_gender"], d["cov_country"] = d["block20_age"], d["block20_gender"], d["Pays"]
    covs = ["cov_age", "cov_gender", "cov_country"]
    five = [1, 2, 3, 4, 5]
    write("delasablonniere_2019_policy_endorse", d, [f"block{b}_{i}" for b in range(2, 7) for i in range(1, 5)], five, covs)
    write("delasablonniere_2019_policy_norms", d, [f"block{b}_{i}" for b in range(7, 12) for i in range(1, 5)], five, covs)
    write("delasablonniere_2019_policy_clarity", d, ["block12_5", "block12_6"] + [f"block13_{i}" for i in range(1, 5)], five, covs)
    write("delasablonniere_2019_prejudice", d, [f"block15_{i}" for i in range(1, 7)], five, covs)
    write("delasablonniere_2019_life_satisfaction", d, [f"block18_{i}" for i in range(1, 6)], five, covs)


if __name__ == "__main__":
    main()
