#!/usr/bin/env python3
# Source: https://osf.io/rqy2f
# DOI: none (the OSF project osf.io/rqy2f has no DOI)
# Walczok, M., & Funk, F. (2025). Victims' Perception Of Judges using generative AI In Judicial Decision-Making [Data set]. OSF. https://osf.io/rqy2f
# Data: data.sav
# License: MIT (stated on the deposit)
# Codebook: Codebook_Study 1.xlsx
# An online experiment: people imagine being the victim in a court case decided by a judge with or without generative AI (S105). Kept: finished interviews with consent to use the data (UM01). The attention items A101_04, ID01_05 and J101_03 are not used and nobody is left out for them. Ethnicity is not carried.
# Item text: not shipped -- Codebook_Study 1.xlsx has the German wording; several lists look adapted from published trust and anthropomorphism scales and no source is named.
# PII: none in the file.
# id is the row position in the source file unless stated above; resp is as recorded unless stated above.

import hashlib
import os
import sys
import urllib.request

import pandas as pd
import pyreadstat

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from irw_validate._checks import run_qc  # noqa: E402

OUT = os.path.join(ROOT, "automated_finding", "irw_output")
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "walczok_2025_ai_judges")
FILES = {
    'data.sav': ('https://osf.io/download/frtg6/',
        'f39f8b413d16b47ef04a10ea0d45c543d658d03fa91432880d3b0c5c8795fe45'),
}

def sav(name):
    """(frame, metadata) of an SPSS file."""
    return pyreadstat.read_sav(raw(name))


def lab(d, m, c):
    """Text of the value labels of column c."""
    return d[c].map({k: v.strip().lower() for k, v in m.variable_value_labels[c].items()})


def raw(name):
    """Download once, check the sha256, return the local path."""
    url, sha = FILES[name]
    os.makedirs(CACHE, exist_ok=True)
    path = os.path.join(CACHE, name)
    if not os.path.exists(path):
        req = urllib.request.Request(url, headers={"User-Agent": "irw-pipeline/1.0"})
        with urllib.request.urlopen(req, timeout=1200) as r:
            body = r.read()
        assert hashlib.sha256(body).hexdigest() == sha, name + " changed at the source"
        with open(path, "wb") as fh:
            fh.write(body)
    with open(path, "rb") as fh:
        assert hashlib.sha256(fh.read()).hexdigest() == sha, name + " changed at the source"
    return path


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
    d, m = pyreadstat.read_sav(raw("data.sav"), encoding="latin1")
    d["id"] = range(1, len(d) + 1)
    d = d[(d["FINISHED"] == 1) & (d["UM01"] == 1)].copy()
    d["cov_condition"] = d["S105"].map({1: "judge without AI", 2: "judge with AI"})
    d["cov_age"] = pd.to_numeric(d["DE01_01"], errors="coerce")
    d.loc[~d["cov_age"].between(18, 99), "cov_age"] = float("nan")
    d["cov_gender"] = d["DE02"].map({1: "female", 2: "male", 3: "diverse"})
    d["cov_law_expertise"] = d["DE06"].where(d["DE06"] > 0)
    d["cov_ai_expertise"] = d["DE09"].where(d["DE09"] > 0)
    covs = ["cov_condition", "cov_age", "cov_gender", "cov_law_expertise", "cov_ai_expertise"]
    r = list(range(1, 8))
    write("walczok_2025_verdict_acceptance", d, ["A101_01", "A101_02", "A101_03"], r, covs)
    write("walczok_2025_justice_satisfaction", d, ["J101_01", "J101_02", "J101_04", "J101_05"], r, covs)
    write("walczok_2025_trust_in_judge", d, [f"T10{i}_0{j}" for i in range(1, 6) for j in range(1, 4)], r, covs)
    write("walczok_2025_judging_as_human_task", d, ["HM01_01", "HM01_02", "HM01_03"], [1, 2, 3, 4, 5], covs)
    write("walczok_2025_anthropomorphism", d, ["ID01_01", "ID01_02", "ID01_03", "ID01_04", "ID01_06"], r, covs)
    write("walczok_2025_ai_attitudes", d, [f"ID02_0{i}" for i in range(1, 7)], r, covs)
    write("walczok_2025_ai_trust_propensity", d, ["ID03_01", "ID03_02", "ID03_03"], r, covs)
    write("walczok_2025_manipulation_check", d, ["PM01_01", "PM01_02", "PM01_03"], r, covs)


if __name__ == "__main__":
    main()
