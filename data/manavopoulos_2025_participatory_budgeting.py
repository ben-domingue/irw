#!/usr/bin/env python3
# Source: https://zenodo.org/records/15534003
# DOI: 10.5281/zenodo.15534003
# Manavopoulos, V. (2025). Dataset from Participatory Budgeting experiments for DEMOTEC project - Questionnaire data [Data set]. Zenodo. https://doi.org/10.5281/zenodo.15534003
# Data: DEMOTEC_PBexperiments_questionnaireData.csv
# License: CC BY 4.0 (stated on the deposit)
# Codebook: https://zenodo.org/api/records/15534003/files/DEMOTEC_PBexperiments_questionnaireData_codebook.pdf/content
# 652 people in trials of participatory budgeting in Cyprus, Greece, Ireland, the Netherlands, Poland, Romania and Scotland, 2022-2023. One questionnaire before the meetings and one after.
# Codebook answers: political efficacy and local authorities 1 completely disagree to 5 completely agree; the average citizen and budgeting 0 definitely disagree to 10 definitely agree; process 0 does not apply at all to 10 applies perfectly.
# Who should decide: 0 is the first of the pair named, 10 the second (1 citizens or politicians, 2 citizens or experts, 3 politicians or experts).
# Budgeting: the same three statements before (wave 1) and after (wave 2) the meetings. -1, -998 and -999 are missing codes. Single questions are not used.
# Item text: shipped for three tables (codebook, English). Political efficacy is close to European Social Survey wording and is held; the sources of the local authority and process items were not traced.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "manavopoulos_2025_participatory_budgeting")
FILES = {
    'DEMOTEC_PBexperiments_questionnaireData.csv': ('https://zenodo.org/api/records/15534003/files/DEMOTEC_PBexperiments_questionnaireData.csv/content',
        'f9bd7e6f381b189558242e26c336278cbe31a72cf912260b9d6cf99b641b3d34'),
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
    d = pd.read_csv(raw("DEMOTEC_PBexperiments_questionnaireData.csv"))
    assert len(d) == 652 and d["id"].is_unique
    d["id"] = range(1, 653)
    d["cov_country"] = d["country"]
    d["cov_cohort"] = d["expCohort"].replace("-999", pd.NA)
    d["cov_gender"] = d["sex"].map({1: "male", 2: "female", 3: "other"})
    d["cov_birth_year"] = d["age"].where(d["age"] > 0).astype("Int64")
    covs = ["cov_country", "cov_cohort", "cov_gender", "cov_birth_year"]
    for name, stem, n, low, high in (("political_efficacy", "polEfficacy", 4, 1, 5), ("local_government", "localGov", 4, 1, 5), ("trust_in_citizens", "trust_citizens", 4, 0, 10), ("who_decides", "demTypePreference", 3, 0, 10), ("process", "processEval", 8, 0, 10)):
        items = [f"{stem}{i}" for i in range(1, n + 1)]
        x = d[["id"] + covs + items].copy()
        x[items] = x[items].where(x[items] >= 0)
        write("manavopoulos_2025_pb_" + name, x, items, list(range(low, high + 1)), covs)
    items = ["PB_eval1", "PB_eval2", "PB_eval3"]
    parts = []
    for wave, end in ((1, "_pre"), (2, "_post")):
        x = d[["id"] + covs + [c + end for c in items]].rename(columns={c + end: c for c in items})
        x["wave"] = wave
        parts.append(x)
    x = pd.concat(parts, ignore_index=True)
    x[items] = x[items].where(x[items] >= 0)
    write("manavopoulos_2025_pb_evaluation", x, items, list(range(0, 11)), ["wave"] + covs)


if __name__ == "__main__":
    main()
