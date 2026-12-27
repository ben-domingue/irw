#!/usr/bin/env python3
# Source: https://doi.org/10.17605/OSF.IO/HWP2F
# DOI: 10.17605/OSF.IO/HWP2F
# Gal, A. v., Zagaria, A., & Piccardi, L. (2025). Refining Pro-Environmental Behavior Measurement: Psychometric properties and Dimensionality of the Italian General Ecological Behaviors Scale [Data set]. OSF. https://doi.org/10.17605/OSF.IO/HWP2F
# Data: data.csv
# License: MIT (stated on the deposit)
# Codebook: none
# The codes of gender, occupation, income and family status are not explained in the deposit and are kept as codes. The letters of the behaviour items are the areas of the scale.
# Item text: not shipped -- the file has item codes only.
# PII: none; the self-made text codes are replaced by the row position.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "vongal_2025_ecological_behavior")
FILES = {
    'data.csv': ('https://osf.io/download/jywf3/',
        '4c3efa8c77f04b3c686e0a77eb61581acc2f3fc779f855147b472bb569946b0e'),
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
    d["cov_age"] = d["Age"]
    d["cov_years_education"] = d["Scol"]
    for a, b in (("gender", "Gend"), ("occupation", "Occup"), ("income", "Income"), ("family_status", "Fam_stat")):
        d["cov_" + a + "_code"] = d[b]
    covs = ["cov_age", "cov_years_education", "cov_gender_code", "cov_occupation_code", "cov_income_code", "cov_family_status_code"]
    write("vongal_2025_climate_anxiety", d, [f"CCAS_{i}" for i in range(1, 14)], [1, 2, 3, 4, 5], covs)
    items = [c for c in d.columns if re.fullmatch(r"(CS|R|AE|CE|RR|V|T)\d+", c)]
    assert len(items) == 26
    write("vongal_2025_ecological_behavior", d, items, [1, 2, 3, 4, 5, 6], covs)


if __name__ == "__main__":
    main()
