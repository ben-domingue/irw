#!/usr/bin/env python3
# Source: https://doi.org/10.34894/MK0MSG
# DOI: 10.34894/MK0MSG
# Bogerd, v. d. N. (2025). Capturing Nature Connectedness [Data set]. DataverseNL. https://doi.org/10.34894/MK0MSG
# Data: NCI_2022.sav; NCI_2023.sav
# License: CC0 1.0 (CC0 1.0 on the DataverseNL record)
# Codebook: none
# Dutch-speaking young adults in two surveys, 1,728 people in 2022 and 1,608 in 2023. Nature Connection Index (6 items, 1 strongly disagree to 7 strongly agree).
# The 2022 file calls the items Verbondenheid_natur2_1 to _6; the 2023 names are used. id is the year followed by the row position. An education code of 9999 is missing.
# Item text: not shipped; the Dutch wording is in the SPSS variable labels, but no permission to copy the Nature Connection Index was found.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "bogerd_2025_nci")
FILES = {
    "NCI_2022.sav": ("https://dataverse.nl/api/access/datafile/499308?format=original",
        "22df696749dde33811851e22dd886e3890b40da68619d592a4dd9d348a4c3fa6"),
    "NCI_2023.sav": ("https://dataverse.nl/api/access/datafile/499309?format=original",
        "4b01c54a5e6904eec392633e79d9879ccae0f177e5e6259ee7741437bb22acdf"),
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
    a = pd.read_spss(raw("NCI_2022.sav"), convert_categoricals=False)
    b = pd.read_spss(raw("NCI_2023.sav"), convert_categoricals=False)
    assert len(a) == 1728 and len(b) == 1608
    a = a.rename(columns={f"Verbondenheid_natur2_{i}": f"NCI_{i}" for i in range(1, 7)} | {"Leeftijd": "Age"})
    parts = []
    for y, x in ((2022, a), (2023, b)):
        x["id"] = [f"{y}_{i}" for i in range(1, len(x) + 1)]
        x["cov_year"], x["cov_age"], x["cov_paid_work"], x["cov_education"] = y, x["Age"], x["PaidWork"], x["Education"].where(x["Education"] < 9)
        parts.append(x)
    write("bogerd_2025_nci", pd.concat(parts, ignore_index=True), [f"NCI_{i}" for i in range(1, 7)], [1, 2, 3, 4, 5, 6, 7], ["cov_year", "cov_age", "cov_paid_work", "cov_education"])


if __name__ == "__main__":
    main()
