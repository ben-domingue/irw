#!/usr/bin/env python3
# Source: https://osf.io/cm295
# DOI: 10.1037/adb0000876
# Paper: Grubbs, Floyd, Griffin, Jennings & Kraus (2022), Moral incongruence and addiction: A registered report. Psychology of Addictive Behaviors, 36(7), 749-761.
# Data: MoralIncongruenceData.sav
# License: CC BY 4.0 (the OSF node's licence, read from the OSF API)
# Codebook: https://osf.io/download/wnbyz/ (Full List of Measures.docx); value labels in the .sav
# US adults, YouGov, wave 1: 2,806 from the general population and 1,557 sports gamblers. Problem
# Gambling Severity Index (9 items, 0-3, those who gambled), Brief Pornography Screen (5, 0-2,
# those who viewed), moral disapproval of seven behaviours (1-7), how often each was done in the
# past year (1-6), and the ASSIST-based follow-ups.
# grubbs_2022_assist: five questions (Q108 urge, Q109 problems, Q110 failed responsibilities, Q111
# others' concern, Q112 failed attempts to stop) by seven behaviours (a alcohol, b tobacco, c
# prescription drugs, d cannabis, e illicit drugs, f pornography, g gambling), each asked only of
# those who did it in the past year. Q108-Q110 run 1-6, Q111-Q112 run 1-3.
# Party, vote, race and income are in the source and not carried.
# Item text: shipped for moral disapproval and behavior frequency (labels); not for the PGSI, the Brief Pornography Screen or the ASSIST questions
# PII: no names, emails or dates of birth. Birth year is used only through the file's age column; state of residence (geographic) and interview times are not carried.
# id is the row position in the source file; resp is as recorded unless stated above.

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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "grubbs_2022_moral_incongruence")
FILES = {
    "MoralIncongruenceData.sav": ("https://osf.io/download/umrfc/",
        "193f64378ca35be1002e9366520b941a8f81bf0edccb8da872e2cbb362fa10cf"),
}


def raw(name):
    """Download once, check the sha256, return the local path."""
    url, sha = FILES[name]
    os.makedirs(CACHE, exist_ok=True)
    path = os.path.join(CACHE, name)
    if not os.path.exists(path):
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (research data)"})
        with urllib.request.urlopen(req, timeout=300) as r, open(path, "wb") as fh:
            fh.write(r.read())
    with open(path, "rb") as fh:
        assert hashlib.sha256(fh.read()).hexdigest() == sha, name + " changed at the source"
    return path


def write(table, wide, items, allowed, covs):
    """Melt `items` ({source column: item code}) and write one IRW table."""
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
    long = long[["id", "item", "resp"] + covs].sort_values(["id", "item"])
    assert not long.duplicated(["id", "item"]).any()
    assert long["id"].nunique() >= 100 and long["item"].nunique() == len(items)
    fails = [c for c in run_qc(long, permitted_values=allowed) if c.status == "fail"]
    assert not fails, fails
    os.makedirs(OUT, exist_ok=True)
    long.to_csv(os.path.join(OUT, table + ".csv"), index=False)
    print(f"{table}: {long['id'].nunique()} ids, {long['item'].nunique()} items, {len(long)} rows")


def main():
    d, m = pyreadstat.read_sav(raw("MoralIncongruenceData.sav"))
    assert d.shape == (4363, 263), d.shape
    d["id"] = range(1, len(d) + 1)
    d["cov_age"] = d["age"]
    covs = ["cov_age"]
    for src, cov in [("W1_sample_type", "cov_sample"), ("gender4", "cov_gender"), ("educ", "cov_education"),
                     ("marstat", "cov_marital_status"), ("ideo5", "cov_ideology"),
                     ("pew_churatd", "cov_church_attendance"), ("pew_religimp", "cov_religion_importance")]:
        d[cov] = d[src].map(m.variable_value_labels[src])
        covs.append(cov)
    write("grubbs_2022_pgsi", d, {f"PGSI_{i}": f"PGSI_{i}" for i in range(1, 10)}, [0, 1, 2, 3], covs)
    write("grubbs_2022_brief_pornography_screen", d, {f"BPS_{i}": f"BPS_{i}" for i in range(1, 6)}, [0, 1, 2], covs)
    sub = "abcdefg"
    write("grubbs_2022_moral_disapproval", d, {f"W1_Q102_{s}": f"Q102_{s}" for s in sub}, list(range(1, 8)), covs)
    write("grubbs_2022_behavior_frequency", d, {f"W1_Q55_{s}": f"Q55_{s}" for s in sub}, list(range(1, 7)), covs)
    write("grubbs_2022_assist", d, {f"W1_Q{q}_{s}": f"Q{q}_{s}" for q in range(108, 113) for s in sub}, list(range(1, 7)), covs)


if __name__ == "__main__":
    main()
