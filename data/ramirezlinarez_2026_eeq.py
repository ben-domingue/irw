#!/usr/bin/env python3
# Source: https://zenodo.org/records/25496201
# DOI: 10.5281/zenodo.25496201
# Ramirez Linarez, J. D., Mendo del Águila, A. L., del Águila Tello, M. L., Pizzan-Tomanguillo, N. D. P., Pizzán-Tomanguillo, S. L., & Tapullima-Mori, C. (2026). Emotional Eater Questionnaire in Peruvian Amazonian adults: dataset and analysis scripts [Data set]. Zenodo. https://doi.org/10.5281/zenodo.25496201
# Data: EEQ_Peru_dataset.csv
# License: CC BY 4.0 (stated on the deposit)
# Codebook: https://zenodo.org/api/records/25496201/files/EEQ%20Peru%20codebook.csv/content
# Answers run 0 to 3 for all three scales; the well-being items were given with four options (never to always), not the usual six. The codes are explained in the codebook of the deposit. Height and weight are not used.
# Item text: not shipped -- published scales; the codebook has no wording and refers to an appendix of the article.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "ramirezlinarez_2026_eeq")
FILES = {
    'EEQ_Peru_dataset.csv': ('https://zenodo.org/api/records/25496201/files/EEQ%20Peru%20dataset.csv/content',
        'f8a69df86f5d5c3eda1af737cda9ebd60574c2e95645213f7d91dd8b1bd81680'),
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
    d = pd.read_csv(raw('EEQ_Peru_dataset.csv'))
    assert len(d) == 502
    d["id"] = range(1, 503)
    d["cov_age"] = d["edad"]
    d["cov_gender"] = d["sexo"].map({'Femenino': 'female', 'Masculino': 'male'})
    d["cov_marital_status"] = d["estado_civil"]
    d["cov_education"] = d["nivel_educativo"]
    covs = ['cov_age', 'cov_gender', 'cov_marital_status', 'cov_education']
    write("ramirezlinarez_2026_eeq", d, [f"CE{i}" for i in range(1, 11)], list(range(0, 4)), covs)
    write("ramirezlinarez_2026_eeq_gad7", d, [f"GAD{i}" for i in range(1, 8)], list(range(0, 4)), covs)
    write("ramirezlinarez_2026_eeq_who5", d, [f"WHO{i}" for i in range(1, 6)], list(range(0, 4)), covs)


if __name__ == "__main__":
    main()
