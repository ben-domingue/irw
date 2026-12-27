#!/usr/bin/env python3
# Source: https://osf.io/462bf
# DOI: none (the OSF project osf.io/462bf has no DOI)
# Shevlin, M., Butter, S., McBride, O., Murphy, J., Miller, J. G., Hartman, T. K., Levita, L., Mason, L., Martinez, A. P., McKay, R., Stocks, T. V. A., Bennett, K. M., Hyland, P., Vallières, F., Valiente, C., Vazquez, C., Contreras, A., Peinado, V., Trucharte, A., & Bertamini, M. (2021). STUDY: Measurement invariance of the Patient Health Questionnaire (PHQ-9) and Generalized Anxiety Disorder (GAD-7) across four European countries during the COVID-19 pandemic [Data set]. OSF. https://osf.io/462bf
# Data: data.sav
# License: CC BY 4.0 (stated on the deposit)
# Codebook: labels in the file
# First wave (spring 2020) of the COVID-19 Psychological Research Consortium surveys in Ireland, Spain and Italy. The people from the United Kingdom are left out because IRW already has that survey.
# Item text: shipped (SPSS variable and value labels).
# PII: none; the panel number pid is replaced by the row position.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "shevlin_2021_phq9_gad7")
FILES = {
    'data.sav': ('https://osf.io/download/zjnhk/',
        '75518603ba50e1ab70773d856cf86f7fcc6fb89bbe37d6a417da52f65da7b609'),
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
    d, m = sav("data.sav")
    d["cov_country"] = d["Europe"].map({2: "Ireland", 3: "Spain", 4: "Italy"})
    d["id"] = range(1, len(d) + 1)
    d["cov_age"] = d["W1_Age_year"]
    d["cov_gender"] = lab(d, m, "W1_Gender")
    d = d[d["cov_country"].notna()]
    covs = ["cov_country", "cov_age", "cov_gender"]
    write("shevlin_2021_phq9", d, [f"W1_Dep_{i}" for i in range(1, 10)], [0, 1, 2, 3], covs)
    write("shevlin_2021_gad7", d, [f"W1_GAD_{i}" for i in range(1, 8)], [0, 1, 2, 3], covs)


if __name__ == "__main__":
    main()
