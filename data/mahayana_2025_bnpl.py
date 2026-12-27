#!/usr/bin/env python3
# Source: https://zenodo.org/records/15881485
# DOI: 10.5281/zenodo.15881485
# Mahayana, M. R. (2025). Factors Influencing Continuance Intention in Using Buy Now Pay Later Feature in the Greater Jakarta [Data set]. Zenodo. https://doi.org/10.5281/zenodo.15881485
# Data: BNPL_Survey_Dataset_Responses_.xlsx
# License: CC BY 4.0 (stated on the deposit)
# Codebook: none
# The sheet Form Responses 1 has 684 answers, 451 of them with scale items (the others do not use the service). The authors analysed 184 of these; all 451 are here.
# The item is the code at the start of the column heading.
# The deposit does not say which end of the scale is agreement.
# Item text: not shipped -- the headings carry the Indonesian wording; the items are adapted from published technology acceptance and system success scales and were not translated in this pass.
# PII: none in the file.
# id is the row position in the source file unless stated above; resp is as recorded unless stated above.

import hashlib
import os
import sys
import urllib.request

import pandas as pd
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from irw_validate._checks import run_qc  # noqa: E402

OUT = os.path.join(ROOT, "automated_finding", "irw_output")
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "mahayana_2025_bnpl")
FILES = {
    'BNPL_Survey_Dataset_Responses_.xlsx': ('https://zenodo.org/api/records/15881485/files/BNPL%20Survey%20Dataset%20(Responses).xlsx/content',
        '43719b27a489642a57f2cc3457095c98214fbf37e6208492acd14d95e5929c5a'),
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
    d = pd.read_excel(raw('BNPL_Survey_Dataset_Responses_.xlsx'))
    d = d.rename(columns={c: c.split(":")[0] for c in d.columns if re.match(r"[A-Z]{2,3}\d:", c)})
    d = d[d["PE1"].notna()].reset_index(drop=True)
    assert len(d) == 451
    d["id"] = range(1, 452)
    d["cov_gender"] = d["Jenis Kelamin"].map({"Perempuan": "female", "Laki-laki": "male", "Laki-Laki": "male", "Pria": "male", "Wanita": "female"})
    d["cov_age"] = d["Usia"].str.replace(" tahun", "")
    scales = {
        'pe': [f"PE{i}" for i in range(1, 5)],
        'ee': [f"EE{i}" for i in range(1, 5)],
        'si': [f"SI{i}" for i in range(1, 4)],
        'fc': [f"FC{i}" for i in range(1, 4)],
        'system_quality': [f"SQ{i}" for i in range(1, 4)],
        'service_quality': [f"SRQ{i}" for i in range(1, 4)],
        'information_quality': [f"IQ{i}" for i in range(1, 5)],
        'satisfaction': [f"SAT{i}" for i in range(1, 4)],
        'continuance': [f"CI{i}" for i in range(1, 4)],
    }
    every = [c for v in scales.values() for c in v]
    d["cov_repeated_row"] = repeated(d, every)
    covs = ['cov_gender', 'cov_age', 'cov_repeated_row']
    for name, items in scales.items():
        write("mahayana_2025_bnpl_" + name, d, items, list(range(1, 8)), covs)


if __name__ == "__main__":
    main()
