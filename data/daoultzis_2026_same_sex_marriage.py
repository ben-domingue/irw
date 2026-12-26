#!/usr/bin/env python3
# Source: https://zenodo.org/records/24868378
# DOI: 10.5281/zenodo.24868378
# Daoultzis, K. C. (2026). Gender role conflict and sociocultural correlates of attitudes toward same-sex marriage and parenthood in Greece: A mixed-methods study [Data set]. Zenodo. https://doi.org/10.5281/zenodo.24868378
# Data: ΠΟΣΟΤΙΚΗ.sav
# License: CC BY 4.0 (stated on the deposit)
# Codebook: none
# Adults in Greece, 784 people. All answers as given; the file's _R copies are not used.
# Attitudes toward same-sex marriage, 17 items, 1-7; filial piety, 16 items, 1-7; gender role beliefs, 10 items, 1-7; attitudes toward lesbians and gay men, 20 items, 1-7; centrality of religiosity, 5 items, 1-5; gender role conflict, 16 items, 1-6.
# Sexual orientation, income, profession and residence are left out.
# Item text: not shipped -- the Greek wording is in the variable labels, but these are Greek versions of published scales with no terms of use found; no value labels on the items.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "daoultzis_2026_same_sex_marriage")
FILES = {
    'ΠΟΣΟΤΙΚΗ.sav': ('https://zenodo.org/api/records/24868378/files/%CE%A0%CE%9F%CE%A3%CE%9F%CE%A4%CE%99%CE%9A%CE%97.sav/content',
        '3c5604ab0c1a2b88e76fb74391da0aae1d0a427a1209eb83ae11ed05d6a7d826'),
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
    d = pd.read_spss(raw("ΠΟΣΟΤΙΚΗ.sav"), convert_categoricals=False)
    assert len(d) == 784
    d["id"] = range(1, 785)
    d["cov_gender"] = d["Gender"].map({1: "female", 2: "male", 3: "agender"})
    d["cov_age"] = d["Age"]
    d["cov_education"] = d["Education"]
    covs = ["cov_gender", "cov_age", "cov_education"]
    for name, p, n, top in (("same_sex_marriage", "ATSM_", 17, 7), ("filial_piety", "DFPS_PL_", 16, 7), ("gender_role_beliefs", "GRBS_", 10, 7),
                            ("atlg", "ATLG_", 20, 7), ("religiosity", "CRS_", 5, 5), ("gender_role_conflict", "GRC_", 16, 6)):
        write("daoultzis_2026_" + name, d, [f"{p}{i}" for i in range(1, n + 1)], list(range(1, top + 1)), covs)


if __name__ == "__main__":
    main()
