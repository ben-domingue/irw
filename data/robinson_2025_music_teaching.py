#!/usr/bin/env python3
# Source: https://repository.lboro.ac.uk/articles/dataset/30085600
# DOI: 10.17028/rd.lboro.30085600
# Paper: Robinson & Jowett (2025), Teacher-student relationship in one-to-one music education: Combined student/teacher questionnaire dataset, Loughborough University.
# Data: combined.sav
# License: CC BY-NC 4.0
# Codebook: none
# 117 music students and 102 one-to-one music teachers. Teacher-student relationship (22 items:
# own and perceived closeness, commitment and complementarity), dyadic cognition (22), basic
# psychological needs (9), psychological safety (7), music participation motives, performance (6)
# and wellbeing in the music environment (15), all 1 "strongly disagree" to 7 "strongly agree".
# cov_role tells students from teachers; each answered about the other. Some motivation and
# wellbeing items were asked of students only.
# Direction: the negatively worded needs items (Q4, Q6, Q9) are already reverse-scored. The labels
# identify them, they correlate positively with the rest, and the file's competence score is the
# plain mean of its columns.
# The self-made participant code, the county and the instrument are not carried.
# Motives: Q1-4 intrinsic, Q5-8 integrated, Q9-12 identified, Q13-16 introjected, Q17-20 external,
# Q21-24 amotivation; the codes keep the number and drop that word (the file has no Q10 or Q14).
# Item text: not shipped -- the variable labels hold the student wording only, and the scales are adapted from published ones; rights to the wording were not checked.
# PII: no names, contact details, dates or locations in the file.
# id is the row position in the source file; resp is as recorded unless stated above.

import hashlib
import os
import re
import sys
import urllib.request

import pandas as pd
import pyreadstat

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from irw_validate._checks import run_qc  # noqa: E402

OUT = os.path.join(ROOT, "automated_finding", "irw_output")
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "robinson_2025_music_teaching")
FILES = {
    "combined.sav": ("https://api.figshare.com/v2/file/download/57798241",
        "9a8a4abdb1449586b0d4c9cad5aa233a99c5da108c80f33e634d1cb7d26c6ec0"),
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
    assert not long.duplicated(["id", "item"] + (["wave"] if "wave" in covs else [])).any()
    assert long["id"].nunique() >= 100 and long["item"].nunique() == len(items)
    fails = [c for c in run_qc(long, permitted_values=allowed) if c.status == "fail"]
    assert not fails, fails
    os.makedirs(OUT, exist_ok=True)
    long.to_csv(os.path.join(OUT, table + ".csv"), index=False)
    print(f"{table}: {long['id'].nunique()} ids, {long['item'].nunique()} items, {len(long)} rows")


def main():
    d, _ = pyreadstat.read_sav(raw("combined.sav"))
    assert d.shape == (219, 174), d.shape
    d["id"] = range(1, len(d) + 1)
    d["cov_role"] = d["Group"].map({1: "student", 2: "teacher"})
    d["cov_age"] = d["Q4_dem1_age"]
    d["cov_gender"] = d["Q5_dem1_gender"].map({1: "female", 2: "male", 3: "another term"})
    for table, pattern, n in [
        ("teacher_relationship", r"MTMR_Q(\d+)_.*", 22),
        ("dyadic_cognition", r"Dyad(?:ic_Cog|_cog)\._Q(\d+)_.*", 22),
        ("basic_needs", r"BPNS__Q(\d+)_.*", 9),
        ("psych_safety", r"Psych\._safety__Q(\d+)", 7),
        ("motivation", r"Motivation_Q(\d+)_.*", 22),
        ("performance", r"Perf_outcomes_Q(\d+)", 6),
        ("wellbeing", r"Subjective_WB_Q(\d+)_.*", 15),
    ]:
        items = {c: re.sub(r"_+", "_", c.replace(".", "")).strip("_") for c in d.columns if re.fullmatch(pattern, c)}
        if table == "motivation":
            items = {c: code.rsplit("_", 1)[0] for c, code in items.items()}
        assert len(items) == n, (table, len(items))
        write("robinson_2025_" + table, d, items, [1, 2, 3, 4, 5, 6, 7], ["cov_role", "cov_age", "cov_gender"])


if __name__ == "__main__":
    main()
