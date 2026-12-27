#!/usr/bin/env python3
# Source: https://zenodo.org/records/18720533
# DOI: 10.5281/zenodo.18720533
# Darko, G., Amidu, A., Akorli, A., Adu Gyan, C., Anokye, G. A., Osei, G., Issaka, J., & Darko, O. (2025). Sociodemographic predictors of health-related quality of life in hypertensive patients in a Ghanaian municipal hospital [Data set]. Zenodo. https://doi.org/10.5281/zenodo.18720533
# Data: PGPH_D_25_04048_hypertension_qol_data.sav
# License: CC BY 4.0 (stated on the deposit)
# Codebook: none
# Answers run 1 to 5. The item codes give the domain and the place in it. The three negative items (pain, need of treatment and negative feelings: PHY1, PHY2 and PSYCH6 in the order of the scoring sheet) rise with all the others in the file, so they had been turned; they are returned to the answer given (6 - x).
# 4 later rows that repeat the whole of an earlier row are dropped.
# Item text: not shipped -- the World Health Organization reserves rights in the WHOQOL-BREF; the file has item codes only.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "darko_2025_whoqol")
FILES = {
    'PGPH_D_25_04048_hypertension_qol_data.sav': ('https://zenodo.org/api/records/18720533/files/PGPH_D_25_04048_hypertension_qol_data.sav/content',
        '360dd5507c5d5fb422f578d1aa238b80241b17d487d7df7d972a153c18f80920'),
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
    d = pd.read_spss(raw('PGPH_D_25_04048_hypertension_qol_data.sav'), convert_categoricals=False)
    for c in ("PHY1", "PHY2", "PSYCH6"):
        d[c] = 6 - d[c]
    assert len(d) == 330
    items = sorted(set(["WHOQOL1", "WHOQOL2"] + [f"{p}{i}" for p, n in (("PHY", 7), ("PSYCH", 6), ("SOC", 3), ("EV", 8)) for i in range(1, n + 1)]))
    d = d[~(d.duplicated() & (d[items].nunique(axis=1) >= 3))].reset_index(drop=True)
    assert len(d) == 326
    d["id"] = range(1, 327)
    d["cov_age_band"] = d["Age_______years"].map({1.0: '18-35', 2.0: '36-50', 3.0: '51-65', 4.0: '66 and above'})
    d["cov_gender"] = d["Sex"].map({1.0: 'male', 2.0: 'female'})
    d["cov_marital_status"] = d["MaritalStatus"].map({1.0: 'single', 2.0: 'married', 3.0: 'divorced', 4.0: 'widowed'})
    d["cov_education"] = d["EducationalLevel"].map({1.0: 'no formal education', 2.0: 'basic', 3.0: 'secondary', 4.0: 'tertiary'})
    d["cov_employment"] = d["Employmentstatus"].map({1.0: 'employed', 2.0: 'unemployed', 3.0: 'self-employed', 4.0: 'retired'})
    d["cov_residence"] = d["Placeofresidence"].map({1.0: 'urban', 2.0: 'rural'})
    covs = ['cov_age_band', 'cov_gender', 'cov_marital_status', 'cov_education', 'cov_employment', 'cov_residence']
    write("darko_2025_whoqol", d, ["WHOQOL1", "WHOQOL2"] + [f"{p}{i}" for p, n in (("PHY", 7), ("PSYCH", 6), ("SOC", 3), ("EV", 8)) for i in range(1, n + 1)], list(range(1, 6)), covs)


if __name__ == "__main__":
    main()
