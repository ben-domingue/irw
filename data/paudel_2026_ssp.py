#!/usr/bin/env python3
# Source: https://figshare.com/articles/dataset/Suicidal_Ideation_Mental_Health_Services_and_Barriers_to_Care_Among_Syringe_Services_Program_Clients_Who_Use_Opioids/32840564
# DOI: 10.6084/m9.figshare.32840564
# Paudel, K., Gautam, K., Pagoto, S., Xu, R., Wickersham, J. A., Altice, F. L., Bhusal, S., Sujan, M. S. H., Copenhaver, M., Hong, C., & Shrestha, R. (2026). Suicidal ideation, mental health services, and barriers to care among syringe services program clients who use opioids. PLOS ONE, 21(7), e0354745. https://doi.org/10.1371/journal.pone.0354745
# Data: SHADE_USA.csv
# License: CC BY 4.0 (stated on the deposit)
# Codebook: none
# Answers are words in the file. PHQ-9 is 0 (not at all) to 3 (nearly every day); barriers 1 (not a barrier) to 4 (strong barrier); willingness 1 (very unwilling) to 5 (very willing), asked of the 140 people with a smartphone.
# Item text: not shipped -- the file has question numbers only.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "paudel_2026_ssp")
FILES = {
    'SHADE_USA.csv': ('https://ndownloader.figshare.com/files/66122735',
        '747f5e21ec918acd34268d70964b48bcc3c4c001b087aa8389de49cc1ec78b13'),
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
    d = pd.read_csv(raw('SHADE_USA.csv'))
    scale = {"Not at all": 0, "Several days": 1, "More than half the days": 2, "Nearly every day": 3,
             "Not a barrier": 1, "Somewhat of barrier": 2, "Moderate barrier": 3, "Strong barrier": 4,
             "Very unwilling": 1, "Unwilling": 2, "Neutral (neither willing nor unwilling)": 3, "Willing": 4, "Very willing": 5}
    for c in [f"Q{i}" for i in range(77, 86)] + [f"Q86_{i}" for i in range(1, 6)] + [f"Q{i}" for i in range(28, 39)]:
        assert d[c].dropna().isin(scale).all(), c
        d[c] = d[c].map(scale)
    assert len(d) == 199
    d["id"] = range(1, 200)
    d["cov_age_band"] = d["agecat"]
    d["cov_gender"] = d["gender"]
    covs = ['cov_age_band', 'cov_gender']
    write("paudel_2026_ssp_phq9", d, [f"Q{i}" for i in range(77, 86)], list(range(0, 4)), covs)
    write("paudel_2026_ssp_barriers", d, [f"Q86_{i}" for i in range(1, 6)], list(range(1, 5)), covs)
    write("paudel_2026_ssp_digital", d, [f"Q{i}" for i in range(28, 39)], list(range(1, 6)), covs)


if __name__ == "__main__":
    main()
