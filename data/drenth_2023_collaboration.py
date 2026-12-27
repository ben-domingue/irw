#!/usr/bin/env python3
# Source: https://doi.org/10.34894/EUXHA2
# DOI: 10.34894/EUXHA2
# Drenth, H., Krijnen, W., van der Weerd, L., Reinders, J. J., & Hobbelen, H. (2023). Geriatric Rehabilitation Care and Interprofessional Collaboration [Data set]. DataverseNL. https://doi.org/10.34894/EUXHA2
# Data: 1b_IPS.sav
# License: CC0 1.0 (CC0 1.0 on the DataverseNL record)
# Codebook: 0_README.pdf
# Staff in geriatric rehabilitation and long-term care in the Netherlands, 190 people, before (T0) or after (T1) a change in working method; people who work on two wards are in the file twice with the same answers and the second copy is left out. Quick Scan of interprofessional collaboration (25, 1-5) and Extended Professional Identity Scale (12, 1-5).
# A 9 in the Quick Scan is a missing code and is dropped. SQS_O_12 is the deposit's own spelling.
# Item text: not shipped; the variable labels are positional (the forms are PDFs of third-party instruments).
# PII: the employee number is replaced by the row position; ward and team are left out.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "drenth_2023_collaboration")
FILES = {
    "1b_IPS.sav": ("https://dataverse.nl/api/access/datafile/358404?format=original",
        "cb91e129990308c0ad0edd12a22f4d379601fd43849723d83d6f2a5b43126c26"),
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
    d = pd.read_spss(raw("1b_IPS.sav"), convert_categoricals=False)
    assert len(d) == 190
    d["id"] = range(1, 191)
    # staff who work on two wards are in the file once per ward with the same answers; keep the first
    qs = [c for c in d.columns if (c.startswith("QS_") or c.startswith("SQS_")) and c.rsplit("_", 1)[1].isdigit()]
    ep = [c for c in d.columns if c.startswith("EPIS_") and c.rsplit("_", 1)[1].isdigit()]
    same = d.duplicated(["Meting", "KDZ", "Geslacht", "Leeftijd", "Locatie", "Professional", "MDO"] + qs + ep) & d[qs + ep].notna().any(axis=1)
    print("second copies left out:", int(same.sum()))
    d = d[~same].copy()
    d["cov_timepoint"], d["cov_gender"], d["cov_age"], d["cov_profession"] = d["Meting"], d["Geslacht"], d["Leeftijd"], d["Professional"]
    covs = ["cov_timepoint", "cov_gender", "cov_age", "cov_profession"]
    five = [1, 2, 3, 4, 5]
    assert len(qs) == 25 and len(ep) == 12
    write("drenth_2023_quickscan", d, qs, five, covs)
    write("drenth_2023_epis", d, ep, five, covs)


if __name__ == "__main__":
    main()
