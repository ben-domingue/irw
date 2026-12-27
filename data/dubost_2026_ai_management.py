#!/usr/bin/env python3
# Source: https://zenodo.org/records/22120031
# DOI: 10.5281/zenodo.22120031
# Dubost, P. (2026). Questionnaire instrument and anonymized responses on ethical AI use in people management [Data set]. Zenodo. https://doi.org/10.5281/zenodo.22120031
# Data: Anonymized_Questionnaire_Responses.xlsx
# License: CC BY 4.0 (stated on the deposit)
# Codebook: https://zenodo.org/api/records/22120031/files/Questionnaire%20Instrument.pdf/content
# Answers run 1 to 5. The file has the wording as column headings; the item codes are ours: a word for the block and the position in it, in the order of the questionnaire (Q9 to Q33). Country, the time stamp and the free text answer are not used.
# Item text: shipped (the column headings are the questions).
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "dubost_2026_ai_management")
FILES = {
    'Anonymized_Questionnaire_Responses.xlsx': ('https://zenodo.org/api/records/22120031/files/Anonymized%20Questionnaire%20Responses.xlsx/content',
        '0421924769e115a950d9e5efc268a814e54e06373751ac79f142a4021afa11d7'),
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
    d = pd.read_excel(raw('Anonymized_Questionnaire_Responses.xlsx'))
    new = {start + i: f"{p}{i + 1}" for p, start, n in [('trust', 9, 4), ('understanding', 13, 5), ('acceptance', 18, 5), ('use', 23, 8), ('scenario', 31, 3)] for i in range(n)}
    d.columns = [new.get(i, str(c).strip()) for i, c in enumerate(d.columns)]
    for i in (2, 6):
        c = d.columns[i]
        d[c] = d[c].where(d[c].map(d[c].value_counts()) >= 4, "other")
    assert len(d) == 282
    d["id"] = range(1, 283)
    d["cov_role"] = d.iloc[:, 2]
    d["cov_age_band"] = d.iloc[:, 3]
    d["cov_gender"] = d.iloc[:, 4]
    d["cov_education"] = d.iloc[:, 5]
    d["cov_work_area"] = d.iloc[:, 6]
    d["cov_organization_size"] = d.iloc[:, 7]
    covs = ['cov_role', 'cov_age_band', 'cov_gender', 'cov_education', 'cov_work_area', 'cov_organization_size']
    write("dubost_2026_ai_management_trust", d, [f"trust{i}" for i in range(1, 5)], list(range(1, 6)), covs)
    write("dubost_2026_ai_management_understanding", d, [f"understanding{i}" for i in range(1, 6)], list(range(1, 6)), covs)
    write("dubost_2026_ai_management_acceptance", d, [f"acceptance{i}" for i in range(1, 6)], list(range(1, 6)), covs)
    write("dubost_2026_ai_management_uses", d, [f"use{i}" for i in range(1, 9)], list(range(1, 6)), covs)
    write("dubost_2026_ai_management_scenarios", d, [f"scenario{i}" for i in range(1, 4)], list(range(1, 6)), covs)


if __name__ == "__main__":
    main()
