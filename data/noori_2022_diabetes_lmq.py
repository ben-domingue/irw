#!/usr/bin/env python3
# Source: https://zenodo.org/records/6968395
# DOI: 10.5281/zenodo.6968395
# Noori, A. J. (2022). Demographic details, as well as questionnaire responses [Data set]. Zenodo. https://doi.org/10.5281/zenodo.6968395
# Data: Article_s_data.xlsx
# License: CC BY 4.0 (stated on the deposit)
# Codebook: none
# Answers run 1 (strongly agree) to 5 (strongly disagree) and are as given, so a high answer is disagreement; some statements are favourable to the medicines and others are not. The answer codes stand above the headings in the file. The item code is LMQ and the number at the start of the heading, which is the number of the statement in the questionnaire. The two totals at the end and the emergency visits are not used.
# Item text: not shipped -- the headings have the English wording of the Living with Medicines Questionnaire, a published scale with no grant found.
# PII: none in the file.
# id is the row position in the source file unless stated above; resp is as recorded unless stated above.

import hashlib
import os
import re
import sys
import urllib.request

import pandas as pd
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from irw_validate._checks import run_qc  # noqa: E402

OUT = os.path.join(ROOT, "automated_finding", "irw_output")
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "noori_2022_diabetes_lmq")
FILES = {
    'Article_s_data.xlsx': ("https://zenodo.org/api/records/6968395/files/Article's%20data.xlsx/content",
        '3d63c1eb4e24ed5d3b5c36b4b1e2d677cbab649fa6a837113279f34df19e6cba'),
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
    d = pd.read_excel(raw('Article_s_data.xlsx'), header=5)
    d.columns = [" ".join(str(c).replace("_", " ").split()) for c in d.columns]
    d.columns = ["LMQ" + re.match(r"(?:LMQ-)?(\d+)", c)[1] if 16 <= i <= 56 else c for i, c in enumerate(d.columns)]
    assert len(d) == 193
    d["id"] = range(1, 194)
    d["cov_gender"] = d["gender"].map({1: 'male', 2: 'female'})
    d["cov_age"] = pd.to_numeric(d["age/year"], errors="coerce")
    d["cov_disease_years"] = pd.to_numeric(d["disease duration/year"], errors="coerce")
    d["cov_marital_status"] = d["social status"].map({1: 'single', 2: 'married', 3: 'divorced', 4: 'widowed'})
    d["cov_education"] = d["education level"].map({1: 'illiterate', 2: 'primary school', 3: 'secondary school', 4: 'college degree'})
    d["cov_residence"] = d["address"].map({1: 'urban', 2: 'rural'})
    d["cov_diabetes_type"] = d["DM type"].map({1: 'type 1', 2: 'type 2'})
    d["cov_chronic_diseases"] = pd.to_numeric(d["no. of chronic diseases"], errors="coerce")
    d["cov_medications"] = pd.to_numeric(d["Number of chronic medications"], errors="coerce")
    d["cov_hba1c"] = pd.to_numeric(d["HbA1C"], errors="coerce")
    covs = ['cov_gender', 'cov_age', 'cov_disease_years', 'cov_marital_status', 'cov_education', 'cov_residence', 'cov_diabetes_type', 'cov_chronic_diseases', 'cov_medications', 'cov_hba1c']
    write("noori_2022_diabetes_lmq", d, [c for c in d.columns if re.fullmatch(r"LMQ\d+", c)], list(range(1, 6)), covs)


if __name__ == "__main__":
    main()
