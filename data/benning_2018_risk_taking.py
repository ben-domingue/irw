#!/usr/bin/env python3
# Source: https://osf.io/a85c2
# DOI: 10.1371/journal.pone.0258826 (paper; the OSF project osf.io/a85c2 has no DOI)
# Benning, S. D., & Edward Smith, J. (2018). Data and analysis files [Data set]. OSF. https://osf.io/a85c2
# Data: self_reports.sav
# License: CC BY 4.0 (stated on the deposit)
# Codebook: none
# Questionnaires of a study that validated a computer task of physical risk taking. Three people whose answers to a questionnaire include values between two answer options (averages) are left out of that questionnaire. Totals, reversed copies (_r) and the scores of the task are not used. SHART items 1-45 make up the risk-taking total of the file and items 46-77 the risk-perception total. The gender codes are not explained in the deposit.
# Item text: not shipped -- the file has no labels; all are published questionnaires.
# PII: none in the file.
# id is the row position in the source file unless stated above; resp is as recorded unless stated above.

import hashlib
import os
import re
import sys
import urllib.request

import pandas as pd
import pyreadstat

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from irw_validate._checks import run_qc  # noqa: E402

OUT = os.path.join(ROOT, "automated_finding", "irw_output")
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "benning_2018_risk_taking")
FILES = {
    'self_reports.sav': ('https://osf.io/download/5cu7b/',
        '9a6b2eadae015edf24856189a3b16b255a2c8eb75184081498d57dbafd864caf'),
}

def sav(name):
    """(frame, metadata) of an SPSS file."""
    return pyreadstat.read_sav(raw(name))


def lab(d, m, c):
    """Text of the value labels of column c."""
    return d[c].map({k: v.strip().lower() for k, v in m.variable_value_labels[c].items()})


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
    d, m = sav("self_reports.sav")
    d["id"] = range(1, len(d) + 1)
    d["cov_age"] = d["AGE"]
    d["cov_gender_code"] = d["GENDER"]
    covs = ["cov_age", "cov_gender_code"]
    for table, prefix, n, allowed in (("ads", "ADS", 29, [1, 2, 3, 4]), ("sdast", "SDAST", 20, [0, 1]), ("bhrq", "BHRQ", 66, [1, 2, 3, 4]), ("dospert_taking", "DOSPERT_RT_", 30, range(1, 8)), ("dospert_perception", "DOSPERT_RP_", 30, range(1, 8)),
                                      ("sss", "SSS", 40, [0, 1]), ("uppsp", "UPPSP", 59, [1, 2, 3, 4]), ("tripm", "Triarc", 58, [1, 2, 3, 4]), ("crs", "CRS", 20, [1, 2, 3, 4, 5])):
        items = [c for c in d.columns if re.fullmatch(prefix + r"\d+", c)][:n]
        x = d[~((d[items] % 1) > 0).any(axis=1)]
        write("benning_2018_" + table, x, items, list(allowed), covs)
    write("benning_2018_shart_taking", d, [f"SHART{i:02d}" for i in range(1, 46)], [1, 2, 3, 4, 5], covs)
    write("benning_2018_shart_perception", d, [f"SHART{i:02d}" for i in range(46, 78)], [1, 2, 3, 4, 5], covs)


if __name__ == "__main__":
    main()
