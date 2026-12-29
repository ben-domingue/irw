#!/usr/bin/env python3
# Source: https://doi.org/10.5061/dryad.601k960
# DOI: 10.5061/dryad.601k960
# Ayllón, S., Alsina, Á., & Colomer, J. (2019). Data from: Teachers' involvement and students' self-efficacy: keys to achievement in higher education [Data set]. Dryad. https://doi.org/10.5061/dryad.601k960
# Data: data.xlsx
# License: CC0 1.0 (stated on the deposit)
# Codebook: README_for_questionnaireUdG.docx of the deposit
# 86,038 course evaluations by students of the University of Girona, 2014 to 2016. An id is one evaluation: the file has no student code, so one student can stand behind several ids. Teacher and course are given as the running codes of the deposit.
# Item text: not shipped -- six items of the evaluation form of the university; the README gives short descriptions only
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "ayllon_2019_teaching")
FILES = {
    'data.xlsx': ('https://zenodo.org/api/records/4936793/files/questionnaireUdG.xlsx/content',
        'cbb86878ed51affd5f61b586587aa5f31efeb415729f34313f38304e8f65580c'),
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
    d = pd.read_excel(raw("data.xlsx"))
    assert len(d) == 86038
    d["id"] = range(1, 86039)
    for a, b in (("year", "year"), ("teacher", "pdi"), ("course", "idassig"), ("field", "ciencia"), ("grade", "nota")):
        d["cov_" + a] = d[b]
    write("ayllon_2019_teaching", d, [f"preg{i}" for i in range(1, 7)], [1, 2, 3, 4, 5], ["cov_year", "cov_teacher", "cov_course", "cov_field", "cov_grade"])


if __name__ == "__main__":
    main()
