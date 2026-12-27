#!/usr/bin/env python3
# Source: https://doi.org/10.34894/WAHJYG
# DOI: 10.34894/WAHJYG
# Vonkeman, C. (2018). The Role of Local Presence in Online Impulse Buying [Data set]. DataverseNL. https://doi.org/10.34894/WAHJYG
# Data: data.sav
# License: CC0 1.0 (CC0 1.0 on the DataverseNL record)
# Codebook: none
# Students in the Netherlands who browsed a sunglasses shop shown as pictures, a 360-degree spin or a virtual mirror, 212 people. Vividness (4), interactivity (5), local presence (5), tangibility (9), feelings about the products (11) and about the website (14), perceived risk (4), urge to buy on impulse (11) and product involvement (5), all 1-7.
# cov_condition: 1 pictures, 2 360-degree spin, 3 virtual mirror. Scale means, the general risk pairs and single questions are left out.
# Item text: not shipped; the Dutch wording is in the SPSS variable labels, but the scales are adapted from published ones and no permission to copy was found.
# PII: the computer number is left out.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "vonkeman_2018_local_presence")
FILES = {
    "data.sav": ("https://dataverse.nl/api/access/datafile/13145?format=original",
        "a64abd9a19ed9364e30378ee14f1d5a2b77af45a3126ffed831cb5d6889be4f5"),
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
    d = pd.read_spss(raw("data.sav"), convert_categoricals=False)
    assert len(d) == 212
    d["id"] = range(1, 213)
    age = pd.to_numeric(d["Age"], errors="coerce")
    d["cov_condition"], d["cov_gender"], d["cov_age"] = d["Condition"], d["Gender"], age.where(age.between(15, 99))
    covs = ["cov_condition", "cov_gender", "cov_age"]
    blocks = {
        "vividness": [f"Viv{i}" for i in range(1, 5)],
        "interactivity": [f"Int{i}" for i in range(1, 6)],
        "local_presence": [f"LP{i}" for i in range(1, 6)],
        "tangibility": [f"{k}{i}" for k in ("P_Tang", "M_Tang", "Spec_") for i in (1, 2, 3)],
        "product_affect": [f"Pos_P_Aff{i}" for i in range(1, 9)] + [f"Neg_P_Aff{i}" for i in (1, 2, 3)],
        "website_affect": [f"Pos_G_Aff{i}" for i in range(1, 7)] + ["Surprise"] + [f"Neg_G_Aff{i}" for i in range(1, 8)],
        "perceived_risk": [f"P_Risk{i}" for i in range(1, 5)],
        "impulse_urge": [f"UTB{i}" for i in (1, 2, 3)] + [f"IBT{i}" for i in range(1, 6)] + [f"UB{i}" for i in (1, 2, 3)],
        "involvement": [f"P_Inv{i}" for i in range(1, 6)],
    }
    for name, items in blocks.items():
        write(f"vonkeman_2018_{name}", d, items, [1, 2, 3, 4, 5, 6, 7], covs)


if __name__ == "__main__":
    main()
