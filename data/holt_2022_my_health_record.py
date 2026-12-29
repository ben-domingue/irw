#!/usr/bin/env python3
# Source: https://doi.org/10.5061/dryad.r2280gbgq
# DOI: 10.5061/dryad.r2280gbgq
# Holt, M., MacGibbon, J., Smith, A., Broady, T., Davis, M., & Newman, C. (2022). Trust in Digital Health dataset [Data set]. Dryad. https://doi.org/10.5061/dryad.r2280gbgq
# Data: data.dta
# License: CC0 1.0 (stated on the deposit)
# Codebook: README of the deposit
# 2,240 people in Australia, a national sample and a sample of communities with a higher risk of HIV and hepatitis. Checklists on My Health Record: 1 chosen, 0 not. The boxes "None of the above" and "No benefits" are not used. 99 (question not asked) is missing. 1,100 people were asked about use and benefits, 658 about opting out.
# Item text: shipped (README)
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "holt_2022_my_health_record")
FILES = {
    'data.dta': ('https://zenodo.org/api/records/7348017/files/TIDH2022_dataset_October22.dta/content',
        'cc95e696230e067877fbdc7b54237e6c97d6c9fcee720776046a94fae6bd50c6'),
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
    d = pd.read_stata(raw("data.dta"), convert_categoricals=False)
    assert len(d) == 2240
    d["id"] = range(1, 2241)
    d["cov_age"] = d["age_merge"].astype("Int64")
    d["cov_gender"] = d["gender_r4"].map({1: "man", 2: "woman", 3: "non-binary", 4: "different term or prefer not to answer"})
    d["cov_education"] = d["education_r3"].map({1: "high school", 2: "tertiary diploma, trade certificate or TAFE", 3: "university degree"})
    d["cov_sample"] = d["recruitmentsource"].map({0: "community sample", 1: "national panel"})
    covs = ["cov_age", "cov_gender", "cov_education", "cov_sample"]
    write("holt_2022_mhr_useful", d, [f"mhr_useful_{i}" for i in range(1, 8)], [0, 1], covs)
    write("holt_2022_mhr_benefits", d, [f"mhr_benefits_{i}" for i in range(1, 9)], [0, 1], covs)
    write("holt_2022_mhr_optout_reasons", d, [f"mhr_whyoptout_{i}" for i in range(1, 10)], [0, 1], covs)


if __name__ == "__main__":
    main()
