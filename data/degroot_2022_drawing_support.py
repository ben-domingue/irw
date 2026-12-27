#!/usr/bin/env python3
# Source: https://doi.org/10.34894/ENKWIA
# DOI: 10.34894/ENKWIA
# de Groot, B., Gorr, N., Kret, M., Rieffe, C., Tsou, Y.-T., & Mendoza Straffon, L. (2022). Development and preliminary validation of a questionnaire to measure parental support for drawing [Data set]. DataverseNL. https://doi.org/10.34894/ENKWIA
# Data: raw_data.zip
# License: CC BY 4.0 (CC BY 4.0 on the DataverseNL record)
# Codebook: 7.Readme.txt (in the deposit)
# Parents of children aged 2 to 12 who answered in Dutch or English, 203 people. Parental Support for Drawing Questionnaire, 20 items, 1-7.
# Item text: not shipped; the variable labels are positional.
# PII: the survey response code is replaced by the row position.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "degroot_2022_drawing_support")
FILES = {
    "raw_data.zip": ("https://dataverse.nl/api/access/datafile/360189?format=original",
        "7c5d2b7432713f95f7c38655ff4817b9b95cc6816c1d5995f1d1f0ac591f116a"),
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
    with zipfile.ZipFile(raw("raw_data.zip")) as z:
        body = z.read(next(n for n in z.namelist() if n.endswith("Phase_4_Validation.sav")))
    with tempfile.NamedTemporaryFile(suffix=".sav") as tmp:
        tmp.write(body)
        tmp.flush()
        d = pd.read_spss(tmp.name, convert_categoricals=False)
    assert len(d) == 203
    d["id"] = range(1, 204)
    d["cov_language"], d["cov_parent_age"], d["cov_parent_gender"], d["cov_child_age"], d["cov_child_gender"] = d["UserLanguage"], d["Demoparentage"], d["Demoparentgender"], d["Demochildage"], d["Demochildgender"]
    items = [c for c in d.columns if c[:3] in ("RSQ", "ENQ", "JAQ", "SCQ", "PRQ")]
    assert len(items) == 20
    write("degroot_2022_drawing_support", d, items, [1, 2, 3, 4, 5, 6, 7], ["cov_language", "cov_parent_age", "cov_parent_gender", "cov_child_age", "cov_child_gender"])


if __name__ == "__main__":
    main()
