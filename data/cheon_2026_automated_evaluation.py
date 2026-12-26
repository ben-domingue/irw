#!/usr/bin/env python3
# Source: https://zenodo.org/records/25518741
# DOI: 10.5281/zenodo.25518741
# Cheon, M., & Yang, J. (2026). Automated performance evaluation, dehumanization, and procedural fairness: Direct associations with risk-taking and unethical pro-organizational behavior [data] [Data set]. Zenodo. https://doi.org/10.5281/zenodo.25518741
# Data: al_Fairness_Direct_Associations_with_Risk-Taking_and_Unethical_Pro-Organizational_Behavior_DATA.xlsx
# License: CC BY 4.0 (stated on the deposit)
# Codebook: none
# Employees whose work was evaluated in the last six months, 302 people. Seven constructs, 37 items, 1-5: automated evaluation (AA), organizational dehumanization (POD), procedural fairness (PPF), digital competence (DD), supervisor discretion (MDE), unethical pro-organizational behavior (UPOB) and calculated risk-taking (CRT).
# Two attention-check items are left out. CRT6 and CRT7 carry the same sentence in the file.
# Item text: not shipped -- the English statements are in the first data row, but they come from published scales with no terms found (the source of the three AA items was not found).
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "cheon_2026_automated_evaluation")
FILES = {
    'al_Fairness_Direct_Associations_with_Risk-Taking_and_Unethical_Pro-Organizational_Behavior_DATA.xlsx': ('https://zenodo.org/api/records/25518741/files/Automated%20Performance%20Evaluation,%20Dehumanization,%20and%20Procedural%20Fairness%20Direct%20Associations%20with%20Risk-Taking%20and%20Unethical%20Pro-Organizational%20Behavior%20DATA.xlsx/content',
        '7d5e856c95d0cc37c98b72561893c6757c43970796750ba941f2bf8ac5f1104e'),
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
    d = pd.read_excel(raw('al_Fairness_Direct_Associations_with_Risk-Taking_and_Unethical_Pro-Organizational_Behavior_DATA.xlsx'))
    assert "electronic system" in d.loc[0, "AA1"]
    d = d.iloc[1:].reset_index(drop=True)
    assert len(d) == 302
    d["id"] = range(1, 303)
    d["cov_age_group"] = d["Unnamed: 4"]
    d["cov_gender"] = d["Unnamed: 5"].str.lower()
    d["cov_education"] = d["Unnamed: 1"]
    covs = ["cov_gender", "cov_age_group", "cov_education"]
    for name, p, n in (("automated_evaluation", "AA", 3), ("dehumanization", "POD", 5), ("procedural_fairness", "PPF", 7), ("digital_competence", "DD", 4),
                       ("supervisor_discretion", "MDE", 4), ("unethical_pro_org", "UPOB", 6), ("risk_taking", "CRT", 8)):
        write("cheon_2026_" + name, d, [f"{p}{i}" for i in range(1, n + 1)], [1, 2, 3, 4, 5], covs)


if __name__ == "__main__":
    main()
