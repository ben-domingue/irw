#!/usr/bin/env python3
# Source: https://zenodo.org/records/5843607
# DOI: 10.5281/zenodo.5843607
# Pernin, J. L. (2022). Intention d'abandonner ses études chez les étudiants et Covid-19 : une application de la théorie du comportement planifié [Data set]. Zenodo. https://doi.org/10.5281/zenodo.5843607
# Data: Data_intention_d_abandonner_ses_études_et_Covid_19.xlsx
# License: CC BY 4.0 (stated on the deposit)
# Codebook: none
# 1 = strongly disagree to 6 = strongly agree; barriers run from 1 (very important barrier) to 6 (not a barrier at all), so a high answer is a weak barrier. The item code is Q and the number of the question, which starts the column heading. Q10 and Q12 to Q18 are among the pandemic items; Q14 and Q15 have other options and are not built, nor are the two attitude items (Q31, Q32). The free text answers and the time taken are not used.
# Item text: shipped (the column headings are the statements).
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "pernin_2022_dropout")
FILES = {
    'Data_intention_d_abandonner_ses_études_et_Covid_19.xlsx': ("https://zenodo.org/api/records/5843607/files/Data%20intention%20d'abandonner%20ses%20%C3%A9tudes%20et%20Covid%2019.xlsx/content",
        '2af7ef9825b1dff2e1aff6c38c2181b28e7abb9e6682be0f5359ed31f3a269c9'),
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
    d = pd.read_excel(raw('Data_intention_d_abandonner_ses_études_et_Covid_19.xlsx'))
    codes = {"Pas du tout d'accord": 1, "Pas d'accord": 2, "Plutôt pas d'accord": 3, "Plutôt d'accord": 4, "D'accord": 5, "Tout à fait d'accord": 6}
    d.columns = ["Q" + str(c).split(".")[0] if str(c)[0].isdigit() else str(c) for c in d.columns]
    for c in ['Q2', 'Q3', 'Q4', 'Q5', 'Q6', 'Q7', 'Q10', 'Q11', 'Q12', 'Q16', 'Q17', 'Q18', 'Q20', 'Q21', 'Q22', 'Q23', 'Q24', 'Q25', 'Q26', 'Q27', 'Q28', 'Q29', 'Q30', 'Q19', 'Q45', 'Q46', 'Q47', 'Q48', 'Q49', 'Q50', 'Q51', 'Q52']:
        d[c] = d[c].str.strip().str.replace("’", "'").map(codes)
    for c in ['Q33', 'Q34', 'Q35', 'Q36', 'Q37', 'Q38', 'Q39', 'Q40', 'Q41', 'Q42', 'Q43', 'Q44']:
        d[c] = pd.to_numeric(d[c].astype(str).str.extract(r"(\d)", expand=False))
    assert len(d) == 415
    d["id"] = range(1, 416)
    d["cov_gender"] = d["Q53"].map({'Une femme': 'female', 'Un homme': 'male', 'Autre': 'other'})
    d["cov_age"] = pd.to_numeric(d["Q55"], errors="coerce")
    d["cov_study_level"] = d["Q56"]
    d["cov_program_type"] = d["Q58"]
    d["cov_residence"] = d["Q1"]
    d["cov_household"] = d["Q8"]
    covs = ['cov_gender', 'cov_age', 'cov_study_level', 'cov_program_type', 'cov_residence', 'cov_household']
    write("pernin_2022_dropout_pandemic", d, ['Q2', 'Q3', 'Q4', 'Q5', 'Q6', 'Q7', 'Q10', 'Q11', 'Q12', 'Q16', 'Q17', 'Q18'], list(range(1, 7)), covs)
    write("pernin_2022_dropout_benefits", d, ['Q20', 'Q21', 'Q22', 'Q23', 'Q24', 'Q25', 'Q26', 'Q27', 'Q28', 'Q29', 'Q30'], list(range(1, 7)), covs)
    write("pernin_2022_dropout_obstacles", d, ['Q33', 'Q34', 'Q35', 'Q36', 'Q37', 'Q38', 'Q39', 'Q40', 'Q41', 'Q42', 'Q43', 'Q44'], list(range(1, 7)), covs)
    write("pernin_2022_dropout_intention", d, ['Q19', 'Q45', 'Q46', 'Q47', 'Q48', 'Q49', 'Q50', 'Q51', 'Q52'], list(range(1, 7)), covs)


if __name__ == "__main__":
    main()
