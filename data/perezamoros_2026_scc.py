#!/usr/bin/env python3
# Source: https://doi.org/10.6084/m9.figshare.32033253
# DOI: 10.6084/m9.figshare.32033253
# Pérez-Amorós, C., Sánchez-Fuentes, M. D. M., Pérez, G. M. S., & Sierra, J. C. (2026). A Measurement Invariance Study of the Sexual Cognitions Checklist Across Sexual Orientation and Gender Identity [Data set]. figshare. https://doi.org/10.6084/m9.figshare.32033253
# Data: Dataset.sav
# License: CC BY 4.0 (stated in the deposit's DataCite record)
# Codebook: none
# How often a thought was had as a positive and as a negative one, 0 (never) to 6. Everybody passed the attention check.
# Item text: not shipped -- the Sexual Cognitions Checklist is a published scale, with no grant found; the variable labels are the item codes and there are no value labels for the items.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "perezamoros_2026_scc")
FILES = {
    'Dataset.sav': ('https://ndownloader.figshare.com/files/63785877',
        '3f7671e6c35cc6638ff619b520cad1c6d82a8180072c778f27f4ccd9f18c27f4'),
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
    d = pd.read_spss(raw('Dataset.sav'), convert_categoricals=False)
    assert len(d) == 1283
    d["id"] = range(1, 1284)
    d["cov_sex_at_birth"] = d["Sex_assigned_at_birth"].map({1.0: 'male', 2.0: 'female'})
    d["cov_gender"] = d["Gender"].map({1.0: 'cisgender', 2.0: 'transgender', 3.0: 'non-binary', 4.0: 'other'})
    d["cov_age"] = d["Age"]
    d["cov_education"] = d["Education_level"].map({2.0: 'primary', 3.0: 'secondary', 4.0: 'upper secondary', 5.0: 'university'})
    d["cov_partnered"] = d["Relationship_status"].map({1.0: 'yes', 2.0: 'no'})
    covs = ['cov_sex_at_birth', 'cov_gender', 'cov_age', 'cov_education', 'cov_partnered']
    write("perezamoros_2026_scc_positive", d, [f"PSC{i}" for i in range(1, 29)], list(range(0, 7)), covs)
    write("perezamoros_2026_scc_negative", d, [f"NSC{i}" for i in range(1, 29)], list(range(0, 7)), covs)


if __name__ == "__main__":
    main()
