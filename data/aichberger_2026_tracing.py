#!/usr/bin/env python3
# Source: https://zenodo.org/records/22734885
# DOI: 10.5281/zenodo.22734884
# Aichberger, M. C., Fetz, K., Leong, S., Kim, H. S., Sherman, D. K., & Müller, T. S. (2026). Discrimination and technology-based disease control. PLOS ONE, 21(9), e0357004. https://doi.org/10.1371/journal.pone.0357004
# Data: D-P20-11890_HU_Berlin_ohne_offene_Nennungen.dta
# License: CC BY 4.0 (stated on the deposit)
# Codebook: none
# 700 people. The checks of attention are left out; -77 is a blank. The federal state is not used.
# Item text: not shipped -- the German wording is in the variable labels, but most blocks are published scales or adapted from them, and the labels are cut short.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "aichberger_2026_tracing")
FILES = {
    'D-P20-11890_HU_Berlin_ohne_offene_Nennungen.dta': ('https://zenodo.org/api/records/22734885/files/D-P20-11890_HU_Berlin_ohne_offene_Nennungen.dta/content',
        '77e30f9d8f96a87c6aded5b2d377abc2f80417b80cdf91b3d8dc06232113c5c9'),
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
    d = pd.read_stata(raw('D-P20-11890_HU_Berlin_ohne_offene_Nennungen.dta'), convert_categoricals=False)
    assert len(d) == 700
    d["id"] = range(1, 701)
    d["cov_gender"] = d["S1"].map({1: "female", 2: "male", 3: "other"})
    d["cov_age_band"] = d["age"]
    d["cov_migration"] = d["S3"].map({1: "no", 2: "yes"})
    covs = ['cov_gender', 'cov_age_band', 'cov_migration']
    write("aichberger_2026_tracing_individualism", d, [f"IndCol{i}" for i in range(1, 15)], list(range(1, 8)), covs)
    write("aichberger_2026_tracing_tightness", d, [f"TL{i}" for i in range(1, 7)], list(range(1, 8)), covs)
    write("aichberger_2026_tracing_libertarian", d, [f"IC{i}" for i in range(1, 7)], list(range(1, 8)), covs)
    write("aichberger_2026_tracing_privacy", d, ["Privacy1", "Privacy2", "Privacy3", "Privacy5", "Reputation1", "Reputation2"], list(range(1, 8)), covs)
    write("aichberger_2026_tracing_attitude", d, ["Attitude1", "Attitude2", "Attitude3", "Attitude4", "PrivacyConcern", "GovSurveillance", "PrivacyViolation"], list(range(1, 7)), covs)
    write("aichberger_2026_tracing_relational", d, ["GovHide", "PeopleHide", "GovAgainst", "PeopleAgainst"], list(range(1, 7)), covs)
    write("aichberger_2026_tracing_masks", d, [f"MaskAttitude{i}" for i in range(1, 5)], list(range(1, 7)), covs)
    write("aichberger_2026_tracing_efficacy", d, [f"Efficacy{i}" for i in range(1, 4)], list(range(1, 7)), covs)
    write("aichberger_2026_tracing_govtrust", d, [f"GovTrust{i}" for i in range(1, 5)], list(range(1, 7)), covs)
    write("aichberger_2026_tracing_selfrisk", d, [f"SelfVul{i}" for i in range(1, 4)], list(range(1, 7)), covs)
    write("aichberger_2026_tracing_commrisk", d, [f"CommVul{i}" for i in range(1, 4)], list(range(1, 7)), covs)
    write("aichberger_2026_tracing_trust", d, [f"GenTrust{i}" for i in range(1, 4)], list(range(0, 11)), covs)
    write("aichberger_2026_tracing_solidarity", d, [f"Solidarity{i}" for i in range(1, 4)] + [f"RevSolidarity{i}" for i in range(1, 4)], list(range(1, 6)), covs)
    write("aichberger_2026_tracing_scenarios", d, ["HealthAuthority", "TechCompanies", "Algorithm"], list(range(1, 6)), covs)


if __name__ == "__main__":
    main()
