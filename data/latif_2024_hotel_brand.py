#!/usr/bin/env python3
# Source: https://doi.org/10.6084/m9.figshare.21710168
# DOI: 10.6084/m9.figshare.21710168
# Latif, W. B., Islam, M. N., Ahammad, I., Forid, M. S., Dona, P. D., & Hasan, M. M. (2024). Determinants of customer-based brand equity on brand image: The moderating role of tourism management and advertisement. Corporate Governance and Organizational Behavior Review, 8(1), 252. https://doi.org/10.22495/cgobrv8i1p22
# Data: Raw_Data.xlsx
# License: CC BY 4.0 (stated on the deposit)
# Codebook: https://ndownloader.figshare.com/files/38515688
# 299 guests. 1 strongly disagree to 5 strongly agree (questionnaire). One 34 in BAWR1_12 is a typing error and is dropped.
# The number after the underscore in the item code is the question number in the questionnaire.
# Item text: not shipped -- the brand equity items follow published scales with no grant found, and the tourism items were not traced; the wording is in Questionnaire.docx, by question number.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "latif_2024_hotel_brand")
FILES = {
    'Raw_Data.xlsx': ('https://ndownloader.figshare.com/files/38515688',
        'ded1cdfe6e30c7e12afef7a7b4b5c88a0de0300f72fc0772205cd140af693272'),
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
    d = pd.read_excel(raw('Raw_Data.xlsx'), sheet_name='Rawdata')
    d = d[pd.to_numeric(d["Gender"], errors="coerce").notna()].reset_index(drop=True)
    assert len(d) == 299
    d["id"] = range(1, 300)
    d["cov_gender"] = d["Gender"].map({1: "male", 2: "female"})
    d["cov_age"] = d["Age"].map({1: "26-35", 2: "36-45", 3: "46-55", 4: "over 55"})
    d["cov_nationality"] = d["Nationality"].map({1: "Bangladeshi", 2: "Non-Bangladeshi"})
    scales = {
        'awareness': ['BAWR1_12', 'BAWR2_13', 'BAWR3_14', 'BAWR4_15', 'BAWR5_16'],
        'association': ['BASS1_17', 'BASS2_18', 'BASS3_19', 'BASS4_20', 'BASS5_21'],
        'superiority': ['BSPR1_22', 'BSPR2_23', 'BSPR3_24', 'BSPR4_25', 'BSPR5_26'],
        'affection': ['BAFF1_27', 'BAFF2_28', 'BAFF3_29', 'BAFF4_30', 'BAFF5_31'],
        'resonance': ['BRES1_32', 'BRES2_33', 'BRES3_34', 'BRES4_35', 'BRES5_36'],
        'csr': ['CSR1_37', 'CSR2_38', 'CSR3_39', 'CSR4_40', 'CSR5_41'],
        'management': ['TMNG1_42', 'TMNG2_43', 'TMNG3_44', 'TMNG4_45', 'TMNG5_46'],
        'advertising': ['ADVR1_47', 'ADVR2_48', 'ADVR3_49', 'ADVR4_50', 'ADVR5_51'],
        'brand_image': ['BIMG1_52', 'BIMG2_53', 'BIMG3_54', 'BIMG4_55', 'BIMG5_56', 'BIMG6_57', 'BIMG7_58', 'BIMG8_59', 'BIMG9_60', 'BIMG10_61'],
    }
    every = [c for v in scales.values() for c in v]
    d["cov_repeated_row"] = repeated(d, every)
    covs = ['cov_gender', 'cov_age', 'cov_nationality', 'cov_repeated_row']
    for name, items in scales.items():
        write("latif_2024_hotel_brand_" + name, d, items, list(range(1, 6)), covs)


if __name__ == "__main__":
    main()
