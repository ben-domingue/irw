#!/usr/bin/env python3
# Source: https://doi.org/10.1371/journal.pone.0283102
# DOI: 10.1371/journal.pone.0283102
# VanDyke, M. S., Lee, N. M., Abitbol, A., & Rush, S. W. (2023). How message appeals and prior product use influence information processing, risk perceptions, trust, attitudes, and genetic test purchase intentions. PLOS ONE, 18(3), e0283102. https://doi.org/10.1371/journal.pone.0283102
# Data: journal.pone.0283102.s001.csv
# License: CC BY 4.0 (stated in the article)
# Codebook: none
# 203 people, assigned at random to one of the message versions (cov_condition is the code of the file). The second heading row has the wording and the third the item codes used here. Race, ethnicity and the write-in answers are not used.
# Item text: not shipped -- the second heading row holds the full wording; the scales are adapted from published ones (ADTRUST and others) with no grant found.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "vandyke_2023_genetictest")
FILES = {
    'journal.pone.0283102.s001.csv': ('https://journals.plos.org/plosone/article/file?type=supplementary&id=10.1371/journal.pone.0283102.s001',
        '22dc72d448ae862367da76053b7ef6f026984dfa9b8779a38cf96dd46560ef7c'),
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
    d = pd.read_csv(raw('journal.pone.0283102.s001.csv'), header=2, encoding='latin-1')
    assert len(d) == 203
    d["id"] = range(1, 204)
    d["cov_condition"] = d["Cond_FINAL"]
    d["cov_age"] = pd.to_numeric(d["AGE"], errors="coerce")
    d["cov_gender"] = d["GENDER"].astype("string").str.lower()
    scales = {
        'ad_trust': ['Trust_Honest', 'Trust_Truthful', 'Trust_Credible', 'Trust_Reliable', 'Trust_Dependable', 'Trust_Accurate', 'Trust_Factual', 'Trust_Complete', 'Trust_Clear', 'Trust_Valuable', 'Trust_Good', 'Trust_Useful', 'Trust_BestDecisions', 'Trust_Likable', 'Trust_Enjoyable', 'Trust_Positive', 'Trust_Rely', 'Trust_Make', 'Trust_Consider', 'Trust_Recommend'],
        'processing': ['InfoPro_Thought', 'InfoPro_Skimmed', 'InfoPro_Connections', 'InfoPro_Notmuch', 'InfoPro_Relate', 'InfoPro_FarMore'],
        'org_trust': ['OrgTrust_believe', 'OrgTrust_neededhelp', 'OrgTrust_interested', 'OrgTrust_truthful', 'OrgTrust_honest', 'OrgTrust_sincere', 'OrgTrust_capable', 'OrgTrust_knowledgeable', 'OrgTrust_commitments'],
        'attitude': ['BelAtt_myself', 'BelAtt_relatives', 'BelAtt_health', 'BelAtt_Good', 'BelAtt_Favorable', 'BelAtt_Positive', 'BelAtt_Effort'],
        'purchase': ['Purchase_Likely', 'Purchase_Consider', 'Purchase_Probable'],
    }
    every = [c for v in scales.values() for c in v]
    covs = ['cov_condition', 'cov_age', 'cov_gender']
    for name, items in scales.items():
        write("vandyke_2023_genetictest_" + name, d, items, list(range(1, 8)), covs)


if __name__ == "__main__":
    main()
