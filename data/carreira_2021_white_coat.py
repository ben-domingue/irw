#!/usr/bin/env python3
# Source: https://doi.org/10.5061/dryad.0rxwdbs1b
# DOI: 10.5061/dryad.0rxwdbs1b
# Carreira, L., Dinis, S., Correia, A., Pereira, A., Belo, R., Madanelo, I., Brito, D., Gomes, R., Monteiro, L., Correia, G., Maia, C., Marques, T., Sousa, R., Abreu, D., Matias, C., Constantino, L., & Rosendo, I. (2021). Does the white coat influence satisfaction, trust and empathy in the doctor-patient relationship in the general and family medicine consultation? - interventional study [Data set]. Dryad. https://doi.org/10.5061/dryad.0rxwdbs1b
# Data: data.xlsx
# License: CC0 1.0 (stated on the deposit)
# Codebook: READ ME of the deposit
# 286 patients of family doctors in Portugal; the doctor wore a white coat in some consultations and regular clothes in others. 666 and 999 are missing.
# Item text: not shipped -- Trust in Physician Scale (Anderson & Dedrick 1990) and Jefferson Scale of Patient Perceptions of Physician Empathy, no grant; the three clothing statements ship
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "carreira_2021_white_coat")
FILES = {
    'data.xlsx': ('https://zenodo.org/api/records/5548241/files/DATA_dryad.xlsx/content',
        'e9bbdb99b0fd97caf5d8c549521fa3b7910bfabb8c76d3b08327086c168bc97c'),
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
    d = pd.read_excel(raw("data.xlsx"))
    assert d.shape == (286, 31)
    d["id"] = range(1, 287)
    d["cov_gender"] = d["1.Gender of Patient"].map({1: "female", 2: "male"})
    coat = [c for c in d.columns if str(c).startswith("B)USE OF WHITE COAT IN THI")]
    assert len(coat) == 1
    d["cov_white_coat_code"] = d[coat[0]].astype("Int64")
    covs = ["cov_gender", "cov_white_coat_code"]
    part = lambda word, n: {f"{i}.{word}": f"{word.split()[-1].lower()}_{i}" for i in range(1, n + 1)}
    write("carreira_2021_physician_trust", d, part("CONFIDENCE", 11), [0, 1, 2, 3, 4], covs)
    write("carreira_2021_physician_empathy", d, part("EMPATHY", 5), [1, 2, 3, 4, 5, 6, 7], covs)
    write("carreira_2021_physician_clothing", d, part("MEDICAL CLOTHING", 3), [0, 1, 2, 3, 4], covs)


if __name__ == "__main__":
    main()
