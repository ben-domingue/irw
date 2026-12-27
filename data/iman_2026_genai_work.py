#!/usr/bin/env python3
# Source: https://zenodo.org/records/24114081
# DOI: 10.5281/zenodo.24114081
# University, B., Iman, J., Jessenia, F., & Halim, E. (2026). Roles of Verification Behavior, Hallucination Risks, and Individual Capabilities in Knowledge Workers' Continued GenAI Usage: A PLS-SEM Approach [Data set]. Zenodo. https://doi.org/10.5281/zenodo.24114081
# Data: B._QuestionnaireResponses.xlsx
# License: CC BY 4.0 (stated on the deposit)
# Codebook: https://zenodo.org/api/records/24114081/files/A.%20Questionnaire%20Table.pdf/content
# Answers run 1 to 5.
# 1 later row that repeats the whole of an earlier row is dropped.
# Item text: not shipped -- the questionnaire table in the deposit has the English wording with the codes and cites published sources for every item; no grant found.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "iman_2026_genai_work")
FILES = {
    'B._QuestionnaireResponses.xlsx': ('https://zenodo.org/api/records/24114081/files/B.%20QuestionnaireResponses.xlsx/content',
        '1ab654b88e8b49bbe71b240605c48a8a2c69e4e5f3437a66e35b341de0511bf2'),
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
    d = pd.read_excel(raw('B._QuestionnaireResponses.xlsx'))
    assert len(d) == 443
    items = sorted(set([f"AL{i}" for i in range(1, 6)]) | set([f"SE{i}" for i in range(1, 6)]) | set([f"PEOU{i}" for i in range(1, 6)]) | set([f"PU{i}" for i in range(1, 6)]) | set([f"PC{i}" for i in range(1, 6)]) | set([f"AHR{i}" for i in range(1, 6)]) | set([f"TR{i}" for i in range(1, 6)]) | set([f"ATUA{i}" for i in range(1, 6)]) | set([f"IVB{i}" for i in range(1, 6)]) | set([f"CUB{i}" for i in range(1, 6)]))
    d = d[~(d.duplicated() & (d[items].nunique(axis=1) >= 3))].reset_index(drop=True)
    assert len(d) == 442
    d["id"] = range(1, 443)
    covs = []
    write("iman_2026_genai_work_literacy", d, [f"AL{i}" for i in range(1, 6)], list(range(1, 6)), covs)
    write("iman_2026_genai_work_self_efficacy", d, [f"SE{i}" for i in range(1, 6)], list(range(1, 6)), covs)
    write("iman_2026_genai_work_ease", d, [f"PEOU{i}" for i in range(1, 6)], list(range(1, 6)), covs)
    write("iman_2026_genai_work_pu", d, [f"PU{i}" for i in range(1, 6)], list(range(1, 6)), covs)
    write("iman_2026_genai_work_privacy", d, [f"PC{i}" for i in range(1, 6)], list(range(1, 6)), covs)
    write("iman_2026_genai_work_hallucination", d, [f"AHR{i}" for i in range(1, 6)], list(range(1, 6)), covs)
    write("iman_2026_genai_work_trust", d, [f"TR{i}" for i in range(1, 6)], list(range(1, 6)), covs)
    write("iman_2026_genai_work_attitude", d, [f"ATUA{i}" for i in range(1, 6)], list(range(1, 6)), covs)
    write("iman_2026_genai_work_verification", d, [f"IVB{i}" for i in range(1, 6)], list(range(1, 6)), covs)
    write("iman_2026_genai_work_continued_use", d, [f"CUB{i}" for i in range(1, 6)], list(range(1, 6)), covs)


if __name__ == "__main__":
    main()
