#!/usr/bin/env python3
# Source: https://zenodo.org/records/5797748
# DOI: 10.5281/zenodo.5797748
# Dolenc, K., Šorgo, A., & Ploj-Virtič, M. (2021). Perspectives on Lessons From the COVID-19 Outbreak for Post-pandemic Higher Education: Continuance Intention Model of Forced Online Distance Teaching. European Journal of Educational Research, volume-11-2022(volume-11-issue-1-january-2022), 163-177. https://doi.org/10.12973/eu-jer.11.1.163
# Data: FODE_UM_SPSS_dataset_educators_EN_SI_Dolenc-PlojVirtic-Sorgo_2020_.sav
# License: CC BY 4.0 (stated on the deposit)
# Codebook: https://zenodo.org/api/records/5797748/files/FODE_UM_Instrument_educators_SI_Dolenc-PlojVirtic-Sorgo(2020).pdf/content
# 407 teachers. 1 strongly disagree to 7 strongly agree (instrument). Item letters follow the order of the instrument.
# The scales split question 8 (support, innovativeness) and question 9 (usefulness, ease of use) by content; 9i and 9j (functions of the environment) are left out. Item Q10c ("difficult") is worded the other way round and is stored as answered.
# Questions 2 to 6 on how often tools were used, and the free text of questions 17 and 18, are not used.
# Item text: not shipped -- the Slovenian wording is in FODE_UM_Instrument_educators_SI (deposit PDF); parts are adapted from published technology acceptance scales.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "dolenc_2021_online_teaching")
FILES = {
    'FODE_UM_SPSS_dataset_educators_EN_SI_Dolenc-PlojVirtic-Sorgo_2020_.sav': ('https://zenodo.org/api/records/5797748/files/FODE_UM_SPSS_dataset_educators_EN_SI_Dolenc-PlojVirtic-Sorgo(2020).sav/content',
        '17c4ce906537c56b149dd802e9e4597f71db4e1936dc43a7b1fba0ae02f8e784'),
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
    d = pd.read_spss(raw('FODE_UM_SPSS_dataset_educators_EN_SI_Dolenc-PlojVirtic-Sorgo_2020_.sav'), convert_categoricals=False)
    assert len(d) == 407
    d["id"] = range(1, 408)
    scales = {
        'support': ['Q8a', 'Q8b', 'Q8c', 'Q8d', 'Q8e', 'Q8f'],
        'innovation': ['Q8g', 'Q8h', 'Q8i'],
        'usefulness': ['Q9a', 'Q9b', 'Q9c', 'Q9d'],
        'ease_of_use': ['Q9e', 'Q9f', 'Q9g', 'Q9h'],
        'attitude': ['Q10a', 'Q10b', 'Q10c', 'Q10d', 'Q10e', 'Q10f', 'Q10g', 'Q10h', 'Q10i', 'Q10j'],
        'outcomes': ['Q11a', 'Q11b', 'Q11c', 'Q11d', 'Q11e', 'Q11f', 'Q11g', 'Q11h'],
        'future_use': ['Q12a', 'Q12b', 'Q12c', 'Q12d', 'Q12e', 'Q12f', 'Q12g'],
    }
    every = [c for v in scales.values() for c in v]
    d["cov_repeated_row"] = repeated(d, every)
    covs = ['cov_repeated_row']
    for name, items in scales.items():
        write("dolenc_2021_online_teaching_" + name, d, items, list(range(1, 8)), covs)


if __name__ == "__main__":
    main()
