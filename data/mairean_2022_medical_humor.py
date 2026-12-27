#!/usr/bin/env python3
# Source: https://zenodo.org/records/6984974
# DOI: 10.5281/zenodo.6984974
# Mairean, C. (2022). Workplace humor, compassion and professional quality of life among medical staff [Data set]. Zenodo. https://doi.org/10.5281/zenodo.6984974
# Data: data.sav
# License: CC BY 4.0 (stated on the deposit)
# Codebook: value labels of the data file
# 189 medical staff in Romania. Items are as answered; the reversed copies in the file (proq4rec, proq10rec) are not used. One answer of 6 to ProQOL6 is dropped. Eight people share all 58 answers with another.
# Item text: not shipped -- the file has item codes only (Compassion Scale, short work-related Humor Styles Questionnaire, ProQOL)
# PII: none in the file.
# id is the row position in the source file unless stated above; resp is as recorded unless stated above.

import hashlib
import os
import sys
import urllib.request

import pandas as pd
import pyreadstat

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from irw_validate._checks import run_qc  # noqa: E402

OUT = os.path.join(ROOT, "automated_finding", "irw_output")
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "mairean_2022_medical_humor")
FILES = {
    'data.sav': ('https://zenodo.org/api/records/6984974/files/Baza%20de%20date.sav/content',
        'fd179f5a697457a173a939e22322c13eeafa70416ec01028d1e1f99528dd365b'),
}

def sav(path):
    x, m = pyreadstat.read_sav(path)
    return x, m.variable_value_labels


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
    d, lab = sav(raw("data.sav"))
    assert len(d) == 189
    d["id"] = range(1, 190)
    d["cov_age"] = d["varsta"]
    d["cov_sex"] = d["gen"].map({1: "male", 2: "female"})
    d["cov_profession"] = d["statut_prof"].map({1: "student", 2: "physician", 3: "clinical psychologist", 4: "nurse", 5: "care assistant"})
    d["cov_marital"] = d["status_marital"].map({1: "married", 2: "unmarried", 3: "divorced", 4: "widowed"})
    covs = ["cov_age", "cov_sex", "cov_profession", "cov_marital"]
    for name, stem, k in (("compassion", "CS", 16), ("work_humor", "swHSQ", 12), ("proqol", "ProQOL", 30)):
        write("mairean_2022_" + name, d, [f"{stem}{i}" for i in range(1, k + 1)], [1, 2, 3, 4, 5], covs)


if __name__ == "__main__":
    main()
