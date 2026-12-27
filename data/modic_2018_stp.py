#!/usr/bin/env python3
# Source: https://figshare.com/articles/Susceptibility_to_persuasion_datafiles/5002082
# DOI: 10.6084/m9.figshare.5002082
# Modic, D., Anderson, R., & Palomäki, J. (2018). We will make you like our research: The development of a susceptibility-to-persuasion scale. PLOS ONE, 13(3), e0194119. https://doi.org/10.1371/journal.pone.0194119
# Data: StP-II.Study1.sav
# License: CC BY 4.0 (stated on the deposit)
# Codebook: none
# Study 1 of the susceptibility to persuasion scale; the holdout file of the deposit is part of the same people and Study 2 has means only. Answers are 1 to 7.
# The answers given are used, not the reversed copies (columns ending in R) or the means. Country is not used.
# Item text: not shipped -- published scales with no grant found; their wording is in the variable labels of the file.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "modic_2018_stp")
FILES = {
    'StP-II.Study1.sav': ('https://ndownloader.figshare.com/files/8423663',
        '20ccc7b65fccd1ed22294e4cb31acff18d2d8c4895e80e1bf8395a3a4753e6f1'),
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
    d = pd.read_spss(raw('StP-II.Study1.sav'), convert_categoricals=False)
    assert len(d) == 779
    d["id"] = range(1, 780)
    d["cov_age_band"] = d["AGEB"]
    d["cov_gender"] = d["SEXB"].map({1: "female", 2: "male"})
    d["cov_education"] = d["EDUB"]
    covs = ['cov_age_band', 'cov_gender', 'cov_education']
    write("modic_2018_stp_cfc", d, [f"CFC__{i:02d}" for i in range(1, 13)], list(range(1, 8)), covs)
    write("modic_2018_stp_nfco", d, [f"NFCO__{i:02d}" for i in range(1, 10)], list(range(1, 8)), covs)
    write("modic_2018_stp_aiss", d, [f"AISS__{s}{i:02d}" for s in "NI" for i in range(1, 11)], list(range(1, 8)), covs)
    write("modic_2018_stp_bscs", d, [f"BSCS__{i:02d}" for i in range(1, 14)], list(range(1, 8)), covs)
    write("modic_2018_stp_sni", d, [f"SNI__N{i:02d}" for i in range(1, 9)] + [f"SNI__I{i:02d}" for i in range(1, 5)], list(range(1, 8)), covs)
    write("modic_2018_stp_cnfu", d, ["CNFU__" + c + str(i) for c, n in (("A", 4), ("C", 4), ("U", 4), ("B", 5)) for i in range(1, n + 1)], list(range(1, 8)), covs)
    write("modic_2018_stp_dospert", d, [f"DSPRT_{i:02d}{s}" for s in "SRFEH" for i in range(1, 7)], list(range(1, 8)), covs)
    write("modic_2018_stp_ads", d, ["ATA__E1", "ATA__E3", "ATA__E6", "ATA__E7", "ATA__S2", "ATA__S4", "ATA__S5"], list(range(1, 8)), covs)
    write("modic_2018_stp_nfc", d, [f"NFCG__{i:02d}" for i in range(1, 19)], list(range(1, 8)), covs)


if __name__ == "__main__":
    main()
