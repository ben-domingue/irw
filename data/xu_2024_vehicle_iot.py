#!/usr/bin/env python3
# Source: https://zenodo.org/records/14501287
# DOI: 10.5281/zenodo.14501287
# Xu, H. (2024). Data for "Key Factors Influencing Behavioral Intention of Vehicle-Mounted Consumer IoT Products" [Data set]. Zenodo. https://doi.org/10.5281/zenodo.14501287
# Data: ey_Factors_Influencing_Behavioral_Intention_of_Vehicle-Mounted_Consumer_IoT_Products_.xlsx
# License: CC BY 4.0 (stated on the deposit)
# Codebook: none
# Answers run 1 to 5. The construct names are in the first header row and the wording in the second; the item codes are ours: a prefix for the construct and the position in the block. The codes of gender, age, education and driving time are not explained and are not used.
# Item text: not shipped -- the wording in the file is adapted from published technology acceptance scales, with no grant found.
# PII: none in the file.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "xu_2024_vehicle_iot")
FILES = {
    'ey_Factors_Influencing_Behavioral_Intention_of_Vehicle-Mounted_Consumer_IoT_Products_.xlsx': ('https://zenodo.org/api/records/14501287/files/Data%20for%20%E2%80%9CKey%20Factors%20Influencing%20Behavioral%20Intention%20of%20Vehicle-Mounted%20Consumer%20IoT%20Products%E2%80%9D.xlsx/content',
        'eae6cf17352f0599de0732b567a584bf308a1496813a34dbd54b4bcac71c0f7a'),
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
    d = pd.read_excel(raw('ey_Factors_Influencing_Behavioral_Intention_of_Vehicle-Mounted_Consumer_IoT_Products_.xlsx'))
    d = d.iloc[1:].reset_index(drop=True)
    new = {start + i: f"{p}{i + 1}" for p, start, n in [('PE', 7, 4), ('EE', 11, 4), ('FC', 15, 4), ('PV', 19, 3), ('HM', 22, 3), ('PR', 25, 3), ('TR', 28, 3), ('BI', 31, 4)] for i in range(n)}
    d.columns = [new.get(i, str(c).strip()) for i, c in enumerate(d.columns)]
    assert len(d) == 294
    d["id"] = range(1, 295)
    covs = []
    write("xu_2024_vehicle_iot_pe", d, [f"PE{i}" for i in range(1, 5)], list(range(1, 6)), covs)
    write("xu_2024_vehicle_iot_ee", d, [f"EE{i}" for i in range(1, 5)], list(range(1, 6)), covs)
    write("xu_2024_vehicle_iot_fc", d, [f"FC{i}" for i in range(1, 5)], list(range(1, 6)), covs)
    write("xu_2024_vehicle_iot_price_value", d, [f"PV{i}" for i in range(1, 4)], list(range(1, 6)), covs)
    write("xu_2024_vehicle_iot_hedonic", d, [f"HM{i}" for i in range(1, 4)], list(range(1, 6)), covs)
    write("xu_2024_vehicle_iot_risk", d, [f"PR{i}" for i in range(1, 4)], list(range(1, 6)), covs)
    write("xu_2024_vehicle_iot_trust", d, [f"TR{i}" for i in range(1, 4)], list(range(1, 6)), covs)
    write("xu_2024_vehicle_iot_intention", d, [f"BI{i}" for i in range(1, 5)], list(range(1, 6)), covs)


if __name__ == "__main__":
    main()
