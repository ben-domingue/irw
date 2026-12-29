#!/usr/bin/env python3
# Source: https://doi.org/10.34894/NQHB6W
# DOI: 10.34894/NQHB6W
# Smeets, M. S. A. G., & Vollmann, M. (2026). Study demands, study resources, and academic burnout among clinical clerks [Data set]. DataverseNL. https://doi.org/10.34894/NQHB6W
# Data: data.zip
# License: CC0 1.0 (CC0 1.0 on the DataverseNL record)
# Codebook: none
# Medical students in clinical rotations in the Netherlands, 120 people. University Demand-Resource Questionnaire (34 items, 1-6) and the student burnout inventory (16, 0-6).
# Reversed copies of the six efficacy items (names ending in r), the imputed age and scale means are left out.
# Item text: not shipped; the wording is in the SPSS variable labels and no permission to copy either scale was found.
# PII: none in the file; the university is left out.
# id is the row position in the source file unless stated above; resp is as recorded unless stated above.

import hashlib
import os
import sys
import tempfile
import urllib.request
import zipfile

import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from irw_validate._checks import run_qc  # noqa: E402

OUT = os.path.join(ROOT, "automated_finding", "irw_output")
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "smeets_2026_clinical_clerks")
FILES = {
    "data.zip": ("https://dataverse.nl/api/access/datafile/656387?format=original",
        "7397d9042dcacca5ccb8618e8c827800a804293011dd19de00f1777757963469"),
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
    with zipfile.ZipFile(raw("data.zip")) as z:
        name = next(n for n in z.namelist() if n.lower().endswith(".sav"))
        body = z.read(name)
    with tempfile.NamedTemporaryFile(suffix=".sav") as tmp:
        tmp.write(body)
        tmp.flush()
        d = pd.read_spss(tmp.name, convert_categoricals=False)
    assert len(d) == 120
    d["id"] = range(1, 121)
    d["cov_gender"], d["cov_age"], d["cov_clerkship_year"] = d["Gender"], d["Age"], d["Year_cs"]
    covs = ["cov_gender", "cov_age", "cov_clerkship_year"]
    udrq = [c for c in d.columns if c[:4] in ("Dem_", "Res_") and c[-1].isdigit()]
    burn = [c for c in d.columns if c.startswith("Bo_") and c[-1].isdigit()]
    assert len(udrq) == 34 and len(burn) == 16, (len(udrq), len(burn))
    write("smeets_2026_udrq", d, udrq, [1, 2, 3, 4, 5, 6], covs)
    write("smeets_2026_burnout", d, burn, [0, 1, 2, 3, 4, 5, 6], covs)


if __name__ == "__main__":
    main()
